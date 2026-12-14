# Site Geology, Surface Power Architecture, Equipment Yard & Orbital Ephemeris Specification

> **Status:** Engineering & Planetary Science Reference Specification (Wave 2 Surface & Ephemeris Baseline)  
> **Scope:** Arcadia Planitia Outpost (12 crew, 3 aligned lavacrete habitats `H1`/`H2`/`H3`, 26-month Alpha window from Arrival → Next Earth Shipment per `docs/DECISIONS.md` `D-004`, `D-009`).  
> **Provenance Discipline:** Every quantitative parameter is tagged per [`docs/PROVENANCE.md`](../PROVENANCE.md) as `measured`, `fitted`, `assumed`, or `placeholder`, with direct citations to the repository's NASA/USGS library under `research/`.

> **HiRISE Terrain & Ephemeris Sync (Authoritative Landing Site):** Updated to exact NASA MRO HiRISE DTM **`DTEEC_035690_2240_035189_2240_A01`** (`game/assets/terrain/arcadia_hirise_meta.json`, Public Domain NASA/JPL-Caltech/University of Arizona): **`43.82184° N, 206.18077° E`** (`153.81923° W`), **MOLA datum `-3,927.365 m`**. `mars_clock.gd` and `test_mars_astronomy.gd` are locked to these exact coordinates (`Sol 1` apparent noon elevation **`40.65°`**, daylight **`11.58 h`**; Equinox noon **`46.18°`** / **`12.31 h`**; N. Summer Solstice noon **`71.37°`** / **`15.98 h`**; N. Winter Solstice noon **`20.99°`** / **`8.64 h`**; Phobos transit peak **`~26.8°–28.5°`**, mean `27.4°`; Deimos peak **`~40.6°`**; Mars NCP altitude **`43.82184°`** due North `+Z`). Historical Wave-2 baseline trade tables below retain the original `39.8° N, 202.1° E` sensitivity-study reference values (`Δφ = +4.02°` poleward).

---

## 1. Site Location & Geology — Arcadia Planitia

### 1.1 Landing Site Coordinates & Physiography

| Parameter | Value | Provenance | Source / Derivation |
| --- | --- | --- | --- |
| **Site Name** | Central-Eastern Arcadia Planitia | `assumed` | Target mid-latitude ice-bearing plain selected for Watney Protocol |
| **Areocentric Coordinates** | **39.8° N, 202.1° E** (157.9° W) | `assumed` | Within Arcadia Planitia shallow-ice belt (`35° N–50° N`, `Piqueux 2019`, Fig. 1) |
| **Mars Reference Spheroid** | Equatorial `3,396.19 km`, Polar `3,376.20 km`, Mean volumetric `3,389.5 km` | `measured` | `Tanaka_2014_USGS-SIM-3292_Geologic_Map_of_Mars_Pamphlet.pdf` p. 7 (Seidelmann et al., 2002) |
| **Elevation (MOLA datum)** | **−4.0 km** (`−4,000 m` ± 200 m regional plains) | `measured` | `Piqueux_2019_9thMars_Shallow_Water_Ice.pdf` p. 2 ("at low elevation (−4 km)"); `Tanaka_2014_USGS-SIM-3292_Description_of_Map_Units.pdf` p. 1 (northern lowlands `−5,000` to `−4,000 m`) |
| **Surface Gravity ($g$)** | **3.721 m s⁻²** (`0.379 g₀`) | `measured` | Standard Mars mean surface gravity (`Drake_2010` p. 19; `NASA_2024_Mars_Surface_Power_Technology_Decision.pdf` p. 2: "~1/3 Earth, ~2× Moon") |
| **Thermal Inertia (TI)** | **200–300 J m⁻² K⁻¹ s⁻¹/²** | `measured` | `Piqueux_2019_9thMars_Shallow_Water_Ice.pdf` p. 2 (MCS/THEMIS: indicative of sandy, cohesive, non-dusty regolith over smooth terrain) |
| **Kilometer-Scale Roughness** | Low (smooth, flat, trafficable plains; ideal for heavy EDL & rover ops) | `measured` | `Piqueux_2019` p. 2; `Tanaka_2014` DMU p. 1 (Lowland & Volcanic plains) |

**Why Arcadia Planitia (−4 km MOLA, 39.8° N) wins NASA site selection:**
1. **Heavy EDL Aerobraking Column (`−4.0 km`):** Every historical robotic lander (`Viking 1/2`, `Pathfinder`, `Spirit/Opportunity`, `Phoenix`) landed below `−1 km` MOLA (`Drake_2008_DRA5_Executive_Summary.pdf` p. 34). At `−4.0 km` MOLA, atmospheric column density is **~43% higher** than at the 0 km datum, dramatically increasing hypersonic deceleration margin for 25–50 t human-class landers (`NASA_ESDMD-001_ADD_RevB_Moon_to_Mars.pdf` §3.4.5.2.5, p. 179).
2. **Lowest-Latitude Accessible Water Ice:** `Piqueux et al. (2019)` (p. 2) identify Arcadia Planitia as a premier *"enabling breakthrough for future crewed missions"* — combining latitudes as low as `35° N` with smooth terrain, sandy `200–300 J m⁻² K⁻¹ s⁻¹/²` regolith (not thick insulating dust), and abundant water ice within centimeters to ~1 m of the surface.

### 1.2 Geological Unit & Stratigraphy (Tanaka et al., 2014 — USGS SIM 3292)

In the legacy Viking-era map, Arcadia Planitia was mapped as the *Arcadia Formation* (`Aa1`–`Aa5`). In `Tanaka_2014_USGS-SIM-3292_Geologic_Map_of_Mars_Pamphlet.pdf` (Table p. 45 & p. 19) and `Tanaka_2014_USGS-SIM-3292_Description_of_Map_Units.pdf` (p. 1), Arcadia Planitia is remapped as an interfingered northern-lowland stratigraphy:

- **Primary Site Unit — `lHl` (Late Hesperian lowland unit) / `Av`–`lAv` (Amazonian to Late Amazonian volcanic units):**
  - `lHl` (`measured`, Tanaka 2014 DMU p. 1): Planar to undulating plains, hundreds of meters to kilometers thick across the northern lowlands (`−5,000` to `−4,000 m`). Interpreted as fluvial/lacustrine/marine and colluvial sediments from circum-lowland outflow channels, **intercalated with and underlain by basaltic lavas and volcaniclastic rocks**, pervasively modified by **periglaciation** and particulate mantling.
  - `Av` / `lAv` (`measured`, Tanaka 2014 DMU p. 1; Pamphlet p. 19): Basaltic flood lavas sourced from Cerberus Fossae, Elysium, and Alba/Olympus Mons extending into Amazonis and Arcadia Planitiae (`meters to tens of meters thick`, subdued wrinkle ridges, sparse impact craters).
  - Local Mantling Overlay — **`mAl` (Middle Amazonian lowland unit)** (`measured`, Tanaka 2014 DMU p. 1): Ice-rich loess, tens of meters thick, with periglacial modification (polygonal patterned ground, pedestal craters, thermokarst).
- **Site Engineering Implication:** The upper `0.3–1.0 m` is dry, desiccated, sandy basaltic regolith with scattered angular basalt cobbles (`2–25 cm`) excavated from underlying `lAv`/`Av` flows by small impacts — providing clean raw aggregate for H1's **lavacrete 3D-printing** and **sintered brick tunnel fabrication** — directly capping a massive, clean buried ice sheet!

### 1.3 Regolith Mineralogy, Bulk Chemistry & Perchlorate Hazard

| Property | Value | Provenance | Source |
| --- | --- | --- | --- |
| **General Mineralogical Analog** | **MGS-1** (Curiosity Rocknest basaltic global soil) | `measured` | `Cannon_2019_Icarus_MGS-1_Mars_Global_Simulant.pdf`; `Cannon_2021_MGS-1_Fact_Sheet.pdf` |
| **Uncompressed Bulk Density ($\rho_{\text{reg}}$)** | `1.29 g cm⁻³` (loose); `1.50–1.75 g cm⁻³` (compacted berm/trench) | `measured` / `assumed` | `Cannon_2021_MGS-1_Fact_Sheet.pdf` (`1.29` measured); compacted value `assumed` for regolith berms |
| **Particle Size Distribution** | Mean `90 µm`, median `60 µm`, range `>0.04–600 µm` (sandy silt + fine dust) | `measured` | `Cannon_2021_MGS-1_Fact_Sheet.pdf` |
| **Modal Mineralogy (wt%)** | Anorthosite/plagioclase `27.1%`, glass-rich basalt `22.9%`, pyroxene `20.3%`, olivine `13.7%`, Mg-sulfate `4.0%`, ferrihydrite `3.5%`, hydrated silica `3.0%`, magnetite `1.9%`, anhydrite `1.7%`, Fe-carbonate `1.4%`, hematite `0.5%` | `measured` | `Cannon_2021_MGS-1_Fact_Sheet.pdf` (consistent with `Ehlmann_Edwards_2014_Mineralogy_of_the_Martian_Surface.pdf` p. 6 northern lowlands weathered/glass-rich basalt) |
| **Bulk Oxides (wt%)** | `SiO₂ 42.9`, `MgO 14.6`, `Al₂O₃ 12.8`, `FeO 11.2`, `CaO 7.4`, `Na₂O 1.5`, `K₂O 0.6`, `TiO₂ 0.6`, `P₂O₅ 0.1`, `MnO 0.1`, `LOI 5.3` | `measured` | `Cannon_2021_MGS-1_Fact_Sheet.pdf` |
| **Soluble Perchlorate ($\text{ClO}_4^-$)** | **~2 mM** in `1 cm³` soil / `25 mL` water leach (`~0.5–0.6 wt%` soil); leach `pH 8.3 ± 0.5` | `measured` | `Hecht_2009_LPSC_Perchlorate_Martian_Soil.pdf` (Phoenix WCL; northern plains analog) |

> **Agricultural & EVA Consequence:** Raw Martian regolith is alkaline (`pH ~8.3`), iron-oxide/basalt-rich, and contaminated with highly soluble, toxic **perchlorate salts** (`Hecht 2009`). This is why the outpost runs **closed-loop hydroponics first** (H2 Player Lab) while Dr. Keiko Takahashi (Lab A) and Dr. Tessa Lindholm (Lab B) research bioremediation and regolith leaching (`research/00-notes/mars-foundation-background.md`).

### 1.4 Subsurface Water Ice Table (Piqueux et al., 2019)

| Parameter | Value | Provenance | Source |
| --- | --- | --- | --- |
| **Depth to Top of Water Ice Table ($d$)** | **0.3–1.0 m** (locally `< 0.2 m` to `~1.0 m` dry overburden; site Rodwell design assumes `0.6 m` dry regolith over ice) | `measured` / `assumed` | `Piqueux_2019_9thMars_Shallow_Water_Ice.pdf` pp. 1–2 (MCS thermal mapping: *"within the top ~1 m"*, *"just a few centimeters below the surface at latitudes as low as 35° N"*, validated to `12 cm` at Phoenix) |
| **Underlying Ice Sheet Thickness** | Multi-decimeter to **tens of meters** (decameter-scale buried debris-covered glacier / excess ice) | `measured` | `Piqueux_2019` p. 2 (overlaps high near-surface SHARAD radar permittivity signatures in Arcadia Planitia and periglacial landforms) |
| **Ice Purity / Regolith Fraction** | `~70–90 vol%` water ice with `10–30 vol%` entrained dust/fines (`BVAD` notes granular soil `1.3 wt%`, hydrated minerals `~8 wt%`, and pure subsurface ice sheets) | `assumed` | `Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf` p. 179 (report p. 165); purity band `assumed` (SHARAD dielectric constraint; full Piqueux 2019 GRL paper is in `CATALOG.md` WANTED) |
| **Subsurface Ice Temperature** | **~200–210 K** (`−73 °C` to `−63 °C`) annual mean at 1–5 m depth | `assumed` | Mid-latitude `39.8° N` annual radiative equilibrium (no direct Arcadia probe; `Piqueux 2019` thermal capacitor model) |
| **Planetary Protection Note** | Arcadia shallow ice overlaps potential Special Region boundary discussions | `measured` | `Piqueux_2019` p. 2 (*"Special Regions of increased potential sensitivity to biological contamination might need to be revisited"*) |

### 1.5 Atmosphere, Pressure & Dust Optical Depth ($\tau$)

| Parameter | Value | Provenance | Source / Derivation |
| --- | --- | --- | --- |
| **Atmospheric Composition** | `95.32% CO₂`, `2.7% N₂`, `1.6% Ar`, `0.13% O₂`, `0.08% CO`, `210 ppm H₂O`, `180 ppm NO` (by volume) | `measured` | `Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf` p. 179 (report p. 165) |
| **Mean Surface Pressure at −4.0 km MOLA** | **8.75 mbar** (`875 Pa`; seasonal CO₂ cycle range **7.5–9.8 mbar**) | `fitted` | Barometric formula from `6.105 mbar` at 0 km MOLA datum with atmospheric scale height $H = RT/(Mg) \approx 11.1\text{ km}$ ($T = 212\text{ K}$, $M = 43.34\text{ g/mol}$): $6.105 \times e^{4.0/11.1} = 8.75\text{ mbar}$; ±15% seasonal polar CO₂ cap condensation cycle (`assumed`) |
| **Surface Air Density ($\rho_{\text{atm}}$)** | `~0.021 kg m⁻³` (~1.7% of Earth sea-level air) | `fitted` | Ideal gas law at `875 Pa`, `215 K`, `M = 43.34 g/mol` |
| **Ambient Surface Temperature** | Diurnal `~175 K` (`−98 °C`) winter predawn to `~275 K` (`+2 °C`) summer noon; mean `~210 K` (`−63 °C`) | `assumed` | Consistent with `BVAD` p. 50 (`130 K–300 K` Mars range) & mid-latitude `39.8° N` TI `250` |
| **Dust Optical Depth ($\tau$, visible 670 nm)** | **Clear N. Spring/Summer:** `0.2–0.4`<br>**Nominal Annual Background:** `0.4–0.6`<br>**Regional Dust Storm:** `1.0–2.5`<br>**Planet-Encircling Global Storm:** `3.0–6.0+` | `measured` / `assumed` | `Hoffman_Kaplan_1997_NASA-SP-6107_Mars_Reference_Mission.pdf` Table 3-22 (p. 201 / report p. 3-113) baselines **`O.D. = 0.4`** (clear sky) and **`O.D. = 6.0`** (worst-case global dust storm); regional band `assumed` |
| **Peak Dust Storm Season** | **$L_s = 180°–330°$** (Northern Autumn / Southern Summer perihelion heating; peak risk `L_s = 210°–290°`) | `measured` | `Drake_2009_NASA-SP-2009-566_DRA5.pdf` p. 14; `Piqueux_2019` p. 1 ("southern mid-latitudes, where spring corresponds to the dusty season") |
| **Paschen Breakdown Voltage Limit** | **500 V DC** max exposed exterior conductor potential | `measured` | `Hoffman_Kaplan_1997_NASA-SP-6107` p. 200 (report p. 3-112): *"Transmission cable masses were calculated using 500 volts due to the Paschen breakdown limit associated with Mars' atmospheric pressure."* |

---

## 2. Surface Power Architecture — Nuclear Primary + Roll-Out Solar Backup

### 2.1 Why Fission Surface Power (FSP) Wins NASA's Trade (2024 Decision + DRA 5.0)

In the **2024 Architecture Concept Review (ACR24)**, NASA officially baselined **nuclear fission power** as the primary surface power generation technology for crewed Mars missions (`NASA_2024_Mars_Surface_Power_Technology_Decision.pdf` pp. 1, 4–5; `NASA_ESDMD-001_ADD_RevB_Moon_to_Mars.pdf` §2.4.3.1, pp. 56–57 & §3.4.4.2.8, p. 173). NASA explicitly traded fission vs. PV+batteries, fuel cells, geothermal, wind, and biogeneration:

1. **Global Dust Storm Survival (Loss-of-Mission Driver):** Regional and planet-encircling dust storms evolve in days and persist for weeks to months (`NASA 2024` p. 2). Dust cleaning (wipers, electrodynamic shields) removes settled surface dust, **but cannot mitigate suspended atmospheric dust** (`NASA 2024` p. 3). At `τ = 4.0–6.0`, solar output collapses by **95–99%** (§2.4 below).
2. **Mid-Latitude Winter & Diurnal Penalty at `39.8° N`:** Solar flux at Mars is at most **43–45%** of Earth (`NASA 2024` p. 2; `BVAD` p. 182). `Drake_2008_DRA5_Executive_Summary.pdf` (p. 31) explicitly bounds solar power viability to **`15° S – 30° N`** — Arcadia Planitia at **`39.8° N`** sits **10° poleward of DRA 5.0's solar limit**, dropping to `9.17 h` of daylight and `25.0°` max sun elevation at Winter Solstice!
3. **24/7 Continuous High-Power Loads (ISRU + 3 Habs + Hydroponics):** `DRA 5.0` (`Drake_2008` pp. 26, 29; `Drake_2010` p. 21) proved that continuous ISRU requires `~25–30 kWe` nuclear vs. `~100 kWe` peak daytime solar (+ massive storage), cutting power system mass by **35%** (`Drake_2008` p. 29) and eliminating "football-field-sized" arrays (`Drake_2010` p. 23; `SP-6107` p. 202: 11–40 football fields for 160 kWe solar!).
4. **Wind & Gravity Structural Loads:** Mars has `~2×` lunar gravity plus wind loads and EDL plume-surface lofted dust (`NASA 2024` p. 2), penalizing huge delicate solar wings while wind energy density in `~0.02 kg/m³` air is far too low for primary power (`NASA 2024` p. 3).
5. **Hybrid Backup Explicitly Endorsed:** Both `NASA 2024` (pp. 1, 3) and `SP-6107` (p. 202) note that **supplementary/backup solar + battery storage** complements fission for daytime peaking, black-start/reactor restart, and localized redundancy.

### 2.2 12-Person, 3-Hab Outpost Electrical Load Budget

| Load Subsystem | Nominal Continuous (kWe) | Peak / Intermittent (kWe) | Keep-Alive / Storm Floor (kWe) | Provenance | Source / Basis |
| --- | --- | --- | --- | --- | --- |
| **Hab 1** (4 crew, ECLSS core, RO water, Medbay, Fab Shop) | `12.0` | `18.0` | `8.0` | `fitted` | Scaled from `Drake_2010` p. 19 (`12.1 kWe` for 6-crew SHAB) + centralized H1 ECLSS/shop |
| **Hab 2** (4 crew, 3 Bio Labs, Autoclave, Cold Storage) | `10.0` | `14.0` | `6.5` | `fitted` | Base habitation + 3 lab cold-plates/hoods/autoclave (`BVAD` Table 3-2) |
| **H2 Hydroponics Agronomy Lab** (LED PPFD racks + pumps + dehumidifier) | `5.0` (early Alpha)<br>`15.0` (expanded) | `20.0` | `2.5` (dimmed maintenance) | `fitted` | `10–40 m²` canopy @ `300–500 µmol/m²/s`, `~2.2 µmol/J` LEDs (`BVAD` p. 182 reports `1.66 µmol/J` 2014 baseline) + 30% HVAC/pump overhead |
| **Hab 3** (4 crew, Compute/SCADA Cluster, Optical/Ka Comms, Teleops) | `13.0` | `16.0` | `6.0` | `fitted` | ISS C&DH `4.08 kW` + CTS `2.90 kW` (`BVAD` Table 3-2, p. 36) + local autonomous datacenter + hab ECLSS |
| **Sabatier ISRU + SOEC Propellant & Buffer-Gas Plant** | `30.0` | `51.0` | `3.6` (ZBO cryocoolers only) | `measured` / `fitted` | `BVAD` Table 4-85 (p. 181): `32 kW` O₂-only, `51 kW` CH₄+O₂, `80 kW` full; `SP-6107` Table 3-20 (p. 193): `3.59 kW` cryo coolers |
| **Subsurface Ice Rodwell / Thermal Drill + Trace-Heated Pipe** | `8.0` | `12.0` | `1.5` (line freeze protection) | `fitted` | Melting `~200–300 L/sol` from `205 K` ice (`~2.2 MJ/kg` incl. permafrost loss) + drill/pump/heat-trace |
| **Pressurized Rover (SEV) & Bot Fleet Charging** | `2.0` (avg) | `10.0` (fast charge) | `0.5` (battery keep-warm) | `assumed` | 120 kWh rover battery recharge over 12–24 h between traverses (`SP-6107` p. 202: 10 kWe rover class) |
| **PMAD & 500 V DC Distribution Losses (~5%)** | `4.2` | `7.1` | `1.4` | `fitted` | `SP-6107` p. 200: `95%` PMAD/transmission efficiency |
| **TOTAL OUTPOST DEMAND** | **84.2 kWe** (94.2 expanded) | **148.1 kWe** (non-coincident ~125) | **30.0 kWe** | `fitted` | — |

**Selected Baseline Power Architecture (`N+1` Fault-Tolerant Hybrid):**
- **Primary Baseload:** **3 × 40 kWe Fission Surface Power (FSP) Units = 120 kWe installed (`80 kWe` firm N+1 continuous)** — two units run at `~90–100%` (or three load-share at `~65–75%` extending core life >10 yr), while losing any single unit still leaves `80 kWe` continuous (`100%` of hab + lab + Rodwell + throttled ISRU). Even a catastrophic double-reactor outage leaves `40 kWe` (`>130%` of the `30 kWe` survival floor!).
- **Supplemental / Backup Solar:** **4 × 80 m² = 320 m² Roll-Out Solar Array (ROSA) field (`22–35 kWe` clear-sky daytime peak)** — handles daytime peaking (rover fast-charge, autoclave/welder surges, H2 photoperiod peak) and provides reactor-independent black-start / emergency daytime power.
- **Energy Storage (BESS):** **250 kWh Lithium-Ion Battery Skid** at H1 Substation (`~1,475 kg` enclosure mass at `5.9 kg/kWh`, `measured`, `BVAD` Table 3-16, p. 52) — absorbs transient loads, bridges FSP trip-to-standby switchover, and holds the `30 kWe` survival floor for `~8.3 hours` in total blackout.

### 2.3 Physical Anatomy & Radiation Standoff Trade of a NASA 40 kWe FSP Unit

| Component / Spec | Value / Design | Provenance | Source / Basis |
| --- | --- | --- | --- |
| **Net Electrical Output** | **40 kWe** per unit (`3×` units = `120 kWe` installed) | `measured` | NASA FSP 40 kWe reference class (`Drake_2010` p. 21: "40-kWe lunar design"; `BVAD` Table 3-16 p. 53: "10–50 kWe targeting a surface habitat"; `ADD Rev B` Table 3-32 p. 174: Kilopower derivative) |
| **Reactor Thermal Power ($Q_{\text{th}}$)** | **~155–167 kWth** (at `24–26%` net Stirling/Brayton conversion efficiency) | `fitted` | `BVAD` Table 3-15 (p. 49): Stirling `31%`, Brayton `25%`; Table 3-16 (p. 52): `23.5%` refractory Brayton/Stirling |
| **Dry Unit Mass (incl. shield)** | `~6,500–8,000 kg` (in-situ regolith-bermed) vs `~10,400 kg` (self-shielded cart) | `fitted` | `BVAD` Table 3-16 (p. 53): `260 kg/kWe` self-shielded FSP (`10.4 t` @ 40 kWe) vs `54–88 kg/kWe` buried/Stirling |
| **Reactor Core & Vessel** | Low-temp stainless-steel / HALEU UO₂–NaK or heat-pipe core (~900–1,100 K); buried in **2.5 m deep excavated pit** surrounded by **2.5–3.0 m thick compacted regolith berm** | `measured` / `fitted` | `Drake_2010` p. 21 ("low operating temperature ... enables stainless steel ... compatible with Mars' CO₂ atmosphere"); `BVAD` Table 3-16 p. 53 ("Emplaced in excavated hole") |
| **Power Conversion Mast** | Vertical cylindrical tower **`~1.4 m` dia × `5.0 m` above grade** housing dual redundant Free-Piston Stirling Engines (or closed-loop He-Xe Brayton turboalternators) + top B₄C/W shadow cap | `assumed` | Scaled from `BVAD` Table 3-16 (p. 53: 10 kWe Kilopower `~4 m` tall) and `NASA 2024` Images 1–2 |
| **Heat-Rejection Radiator Canopy** | Iconic **folding conical / umbrella titanium–carbon-composite heat-pipe radiator**, **`~7.5 m` outer diameter** (12–16 trapezoidal petals) centered **`~6.5 m` above grade** (`~35–42 m²` planform / `~60–72 m²` two-sided radiating area rejecting `~115–127 kWth`) | `fitted` | Stefan-Boltzmann law at `T_rad = 450–470 K`, `ε = 0.88`, `T_sink = 220 K` (`q = 1.75–1.93 kW/m²/side`, 1.7× two-sided view factor); matches `BVAD` Table 3-15 Brayton `469 K` / Stirling `567 K` |
| **Radiator Surface Appearance** | **Matte white / silver-white Z-93 or Silver-Teflon high-emissivity ceramic coating.** Peak emission at **`λ ≈ 6.1–6.4 µm` (mid-IR) — ZERO visible red glow!** Shimmers thermally in LWIR and stays frost-free on −100 °C winter mornings. | `measured` / `fitted` | `BVAD` Table 3-19 (p. 55: Silver Teflon & Z-93 white coating); Wien's law $\lambda_{\max} = 2898 / 460\text{ K} = 6.3\text{ }\mu\text{m}$ |
| **PMAD / Transformer Skid** | Weatherproof aluminum enclosure (`2.2 × 1.4 × 1.3 m`) outside berm; rectifies alternator output to **500 V DC** (strictly ≤ Paschen breakdown limit!) | `measured` / `assumed` | `SP-6107` p. 200 (500 V Paschen limit in Mars CO₂) |
| **Power Trunk Cabling** | Dual redundant **buried/armored 500 V DC cables** (earth-trenched `0.3 m` deep with surface orange/yellow warning marker posts every 15 m) running to H1 Electrical Substation | `assumed` | `ADD Rev B` Table 3-32 (p. 174: "Derivative of cables used in Earth ... solar farms, offshore wind farms, undersea cabling") |

#### The DRA 5.0 Standoff vs. Regolith Berming Trade (Why 150 m Beats 1,000 m)

- **DRA 5.0 Unbermed Baseline (`Drake_2010` p. 21; `SP-6107` p. 201):** NASA adopted a crew radiation dose limit of **`< 5 rem/yr` (`50 mSv/yr`)** from the surface reactor. Without local regolith shielding, DRA 5.0 relies on a shaped onboard metallic shield plus **`1,000 m` separation distance** (`50 mSv/yr` toward the hab, `500 mSv/yr` in other directions) — requiring a heavy 1 km cable run (high $I^2R$ loss at 500 V DC!) and 30–40 sols of autonomous deployment.
- **Arcadia Planitia Bermed/Pit-Emplaced Upgrade (`d = 150 m` from H1):** Because Hab 1 landed with a heavy autonomous regolith excavator to dig basements and print hab shells, the outpost excavates a **2.5 m deep pit** and piles a **2.5–3.0 m thick compacted regolith berm** (`ρ ≈ 1.5 g/cm³`, column mass `375–450 g/cm²`) around each reactor vessel (`BVAD` Table 3-16 p. 53).
- **Shielding Physics Check (`fitted`):**
  - Moving from `1,000 m` to `150 m` raises unshielded $1/r^2$ flux by $(1000/150)^2 = 44.4\times$.
  - Using a conservative effective tenth-value thickness (TVL) for fission neutrons + capture gammas in dry basaltic regolith of **`~105 g cm⁻²` (`~0.70 m` at `1.5 g cm⁻³`)** (`assumed`):

| Regolith Berm Thickness | Column Mass ($\text{g/cm}^2$) | Attenuation Factor | Dose at `150 m` (1× 40 kWe) | Dose at `150 m` (3× 40 kWe) | vs. DRA 5.0 Limit (`50 mSv/yr`) |
| --- | --- | --- | --- | --- | --- |
| `0.0 m` (unbermed cart) | `0` | `1.00` | `2,222 mSv/yr` | `6,667 mSv/yr` | **FAIL (133× over)** |
| `1.5 m` | `225` | `7.20 × 10⁻³` | `16.0 mSv/yr` | `48.0 mSv/yr` | Marginal (96% of limit) |
| `2.0 m` | `300` | `1.39 × 10⁻³` | `3.09 mSv/yr` | `9.26 mSv/yr` | PASS (18.5% of limit) |
| **`2.5 m` (Baseline)** | **`375`** | **`2.68 × 10⁻⁴`** | **`0.60 mSv/yr`** | **`1.79 mSv/yr`** | **PASS (3.6% of limit — 28× margin)** |
| `3.0 m` | `450` | `5.18 × 10⁻⁵` | `0.12 mSv/yr` | `0.35 mSv/yr` | PASS (0.7% of limit) |

- **Atmospheric Skyshine Note:** Mars's thin `8.75 mbar` CO₂ atmosphere has a vertical column mass of only `~23 g cm⁻²` (vs. Earth's `1,033 g cm⁻²`), making neutron/gamma atmospheric back-scatter ("skyshine") ~40× weaker than on Earth; a modest overhead boron-carbide/tungsten shadow cap beneath the Stirling head keeps total crew dose `< 2–3 mSv/yr` (`< 1%` of natural Martian surface GCR background). Meanwhile, shortening the cable from `1,000 m` to `~150 m` cuts 500 V DC conductor mass and ohmic losses by **~85%** — and keeps the FSP farm dramatically visible on the western horizon!

### 2.4 Supplemental / Backup Roll-Out Solar Array Field (ROSA / MegaFlex Class)

**System Design (`fitted` / `assumed`):**
- **Technology:** **4 × `80 m²` active roll-out photovoltaic blankets** (`20.0 m × 4.0 m` per wing, **`320 m²` active cell area**, `~350 m²` gross frame area) derived from NASA **iROSA** (`16.25 kg/kWe` array-only in LEO, `BVAD` Table 3-16 p. 51) / UltraFlex (`BVAD` Table 3-16 p. 53), mounted on low-profile Martian wind-braced stanchions (static **`40°` tilt facing South**, equal to site latitude `39.8° N` for optimal annual + winter yield).
- **Row Pitch (Zero Winter-Noon Self-Shading):** At `40°` tilt, panel top height is `4.0 × sin(40°) = 2.57 m` (`~3.1 m` above grade on `0.5 m` wind-clearance pedestals) and horizontal depth is `3.06 m`. At Winter Solstice noon (`25.0°` sun elevation), shadow length is `2.57 / tan(25.0°) = 5.51 m` → minimum no-shade pitch `8.57 m` → **design pitch `9.0 m` center-to-center**. Total 4-row field footprint: **`22 m (E–W) × 33 m (N–S)` (`726 m²` graded pad)**, fitted with autonomous **electrodynamic dust shields (EDS)** and rail-mounted wiper bots (`NASA 2024` p. 3).
- **Cell & System Efficiency:** `28%` triple-junction IMM3J cells (`BVAD` Table 3-16 p. 53: Mars `28%` static PV) × `0.92` packing × `0.94` MPPT/PMAD × `0.92` nominal dust allowance = **`22.4%` net bus efficiency** (`fitted`).
- **Top-of-Atmosphere Insolation:** $S_{\text{TOA}} = 1361 / r^2\text{ W m}^{-2}$ → **`586 W m⁻²`** mean (`1.524 AU`), **`490 W m⁻²`** aphelion (`1.666 AU`, $L_s=71°$), **`713 W m⁻²`** perihelion (`1.381 AU`, $L_s=251°$) (`fitted` from `1,361 W/m²` solar constant, `BVAD` p. 15 cites `1,367 W/m²` Earth/Moon mean).

#### Modeled Output of the 320 m² Backup Solar Field at `39.8° N` (`fitted`)

*(Radiative transfer model: Beer-Lambert direct beam $I_{\text{dir}} = S_{\text{TOA}} e^{-\tau/\cos z}$ + Appelbaum & Flood forward-scattered Martian dust sky diffuse + `0.22` regolith albedo ground bounce, integrated over 240 steps across the `24.66 h` sol.)*

| Season / Weather Condition | $L_s$ (°) | Dust $\tau$ | Noon Horiz. $G_h$ (W/m²) | Noon 40° Tilt $G_t$ (W/m²) | Daily Energy $H_t$ (kWh/m²/sol) | **320 m² Peak Output (kWe)** | **320 m² Daily Yield (kWh/sol)** | **24-h Avg (kWe)** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Arrival (Late N. Winter)** | `346.9°` | `0.4` | `339` | `432` | `3.00` | **31.0 kWe** | `215 kWh` | `8.7 kWe` |
| **N. Vernal Equinox** | `0.0°` | `0.4` | `359` | `434` | `3.14` | **31.1 kWe** | `225 kWh` | `9.1 kWe` |
| **N. Summer Solstice (Aphelion)** | `90.0°` | `0.3` | `427` | `406` | `3.38` | **29.1 kWe** | `242 kWh` | `9.8 kWe` |
| **N. Autumn Equinox** | `180.0°` | `0.4` | `406` | `490` | `3.54` | **35.1 kWe** | `254 kWh` | `10.3 kWe` |
| **N. Winter Solstice (Clear)** | `270.0°` | `0.5` | `212` | `308` | `1.62` | **22.1 kWe** | `116 kWh` | `4.7 kWe` |
| **Winter Regional Dust Storm** | `270.0°` | `1.5` | `107` | `108` | `0.51` | **7.8 kWe** | `36.6 kWh` | `1.5 kWe` |
| **Global Dust Storm** | `270.0°` | `4.0` | `19.5` | `17.7` | `0.07` | **1.3 kWe** | `5.0 kWh` | `0.20 kWe` |
| **Severe Global Storm (`SP-6107`)** | `270.0°` | `6.0` | `5.0` | `4.5` | `0.02` | **0.3 kWe** | `1.1 kWh` | `0.05 kWe` |

> **Engineering Takeaway:** On clear sols, this compact `320 m²` ROSA field delivers **`22–35 kWe` daytime peak** — ideal for shaving daytime surges and keeping a cold-dark base alive during daylight. Yet during a winter global dust storm (`τ = 4–6`), output craters to **`0.3–1.3 kWe`** (`< 1%` of nominal base load) — visually and mechanically proving NASA's 2024 Fission Decision!

---

## 3. Heavy Mars Surface Equipment Yard & Site Master Plan

### 3.1 Godot World Coordinate Convention (`site_builder.gd` Continuity)

Existing codebase (`game/scripts/site/site_builder.gd` lines 42–50, 967–976; `mars_sky.gdshader` lines 67–72):
- **Hab Centers along `Z = 0` (`y_grade = -0.02 m`):**
  - **H1 (West — Heavy Infra, Power, ECLSS, Medbay):** `x = -30.0 m` (outer shell `x ∈ [-41.3, -18.7]`, `z ∈ [-5.4, +5.8]`)
  - **H2 (Center — Player, Wet Lab, Agronomy):** `x = 0.0 m` (outer shell `x ∈ [-11.3, +11.3]`, `z ∈ [-5.4, +5.8]`)
  - **H3 (East — Compute, Comms, Autonomy):** `x = +30.0 m` (outer shell `x ∈ [+18.7, +41.3]`, `z ∈ [-5.4, +5.8]`)
- **Buried Brick Tunnels:** `x ∈ [-18.7, -11.3]` and `x ∈ [+11.3, +18.7]` along `z = 0` (`crown at y = -0.16 m`). **Keep `z ∈ [-8, +8]` between habs strictly clear of excavations or heavy point loads.**
- **EVA Airlocks:** On the **`+Z` face (`z = +5.8 m`)** of all three habitats.
- **Current Terrain Bounds:** `X ∈ [-180, +180]`, `Z ∈ [-120, +120]` (`360 m × 240 m`). *(Wave 2 Note: If extending full 150 m standoff from H1's west wall `x = -41.3`, extend `world_x0` from `-180` to `-220`; otherwise `x = -168 m` gives `127 m` from H1 / `168 m` from H2 inside the existing terrain slab!)*
- **Compass Axis Note (IMPORTANT for Wave 2 Builders):** In the existing `mars_clock.gd` & `mars_sky.gdshader`, `+X = East`, `-X = West`, **`-Z = South` (noon sun arc)**, and **`+Z = North` (airlocks & North Celestial Pole)**. *(Note: In a standard right-handed Godot frame where `+X = East` and `+Y = Up`, true North is `-Z` and true South is `+Z` — see §4.4 for the exact vector spec so Wave 2 builders keep solar-panel tilt aligned with the sun's actual sky hemisphere!)*

### 3.2 Master Exterior Site Map (Top-Down XZ Schematic)

```text
                                     -Z  (Solar Arc Side in current mars_clock.gd)
                                     ^
  x=-170           x=-105..-65       |        x=-30          x=0          x=+30          x=+66
                                     |
                   +---------------+ |
                   | ROSA SOLAR    | |
                   | FIELD (320m2) | |   [RETIRED 3D-PRINTER
  [FSP-1 40kWe]    | 4x 20m x 4m   | |    GANTRY & EXCAVATOR]
   (Bermed Pit)    +---------------+ |     (x=-50, z=-26)
   (x=-168,z=-30)                    |                                                [MET MAST]
                                     |   [H1 SUBSTATION &                             (x=+66,z=-14)
  [FSP-2 40kWe] === 500V DC Trunk ======= 250kWh BESS]
   (Bermed Pit)    (Buried Cable)    |   (x=-52, z=-12)
   (x=-168,z=-12)                    |
                                     |  +--------+   +--------+   +--------+
  [FSP-3 40kWe]                      |  |  HAB 1 |===|  HAB 2 |===|  HAB 3 |  [BOT DOCK]
   (Bermed Pit)                      |  | (WEST) |   |(PLAYER)|   | (EAST) |  (x=+48,z=+4)
   (x=-168,z=+6)                     |  +---++---+   +---++---+   +---++---+
                                     |      ||           ||           ||  (Airlocks +Z)
                   [ICE RODWELL RIG]===Pipe=+         [TAU/REG]       |       [2.5m Ka-DISH]
                    (x=-68, z=+10)   |                 POST           |       (x=+62, z=+12)
                                     |               (x=+2,z=+14)     |
                                     |         [SEV ROVER]  [UTILITY  |  [OPTICAL LASERCOMM]
                   +---------------+ |         (x=-14,z=+24) CART]    |   (x=+52, z=+18)
                   | SABATIER ISRU | |                     (x=+14,z=+22)
                   | & CRYO TANKS  | |
                   | (x=-66, z=+38)| |
                   +---------------+ |
                                     v
                                    +Z  (Airlock Front Apron)
```

### 3.3 Equipment Yard Manifest — Exact Engineering Specs & Placement

#### A. Fission Surface Power (FSP) Bermed Farm (`3 × 40 kWe`)
- **Placement (Live Synced):** `FSP-1` at `(-147, 0, -30)`, `FSP-2` at `(-147, 0, -10)`, `FSP-3` at `(-147, 0, +10)` (`20 m` center-to-center spacing, `106.2 m` west of H1 wall; combined dose with `2.5 m` berms is `3.58 mSv/yr` — `14×` below DRA 5.0's `50 mSv/yr` limit! `FSP-4/5` reserved on Ship 5 at `(-147, +30/-50)` for Block 2 occupancy).
- **Dimensions (per unit):** Excavated pit `3.0 m` dia × `2.5 m` deep; surrounding compacted basalt-regolith berm `10.8 m` outer dia × `2.65 m` high; conversion tower `1.4 m` dia × `5.0 m` above grade; **umbrella/conical folding radiator canopy `7.5 m` dia** at `y = 6.2–7.2 m` (16 matte-white Z-93 coated composite heat-pipe petals tilted `~15°`); PMAD/500 V DC converter skid `2.2 × 1.4 × 1.3 m` outside berm (`fitted`/`assumed`).
- **Infrastructure Link:** Buried dual-redundant armored 500 V DC trunk cable running east to **H1 Electrical Substation & 250 kWh BESS** at **`(-47.5, 0, -10.0)`** (`6.4 × 3.8 × 2.7 m` containerized switchgear with `1 bar N₂` hermetically pressurized Paschen-safe breaker canisters + battery rack + external passive fins).

#### B. Supplemental Roll-Out Solar Array (ROSA) Field (`320 m²` Active)
- **Placement (Live Synced):** Center **`(+94.5, 0, +3.0)`** on the ultra-flat East Solar Terrace, with `ROSA_Inverter_MPPT_Skid` (fitted w/ `1 bar N₂` Paschen breaker canisters) at **`(+75.5, 0, +3.0)`** and armored `500 V DC` feeder running west along `z = -10.0` into H1 Substation.
- **Dimensions:** `4` parallel E–W rows spaced **`9.0 m`** apart N–S (`z = -10.5, -1.5, +7.5, +16.5`). Each row is a **`20.0 m × 4.0 m`** (`80 m²`) tensioned roll-out carbon-boom blanket tilted `40°` toward South (`-Z`, `max top height 3.12 m`, bottom edge `0.55 m` above grade), with central drive-mast reel housing and brushed aluminum EDS bus bars (`fitted`).
- **Ties to Crew:** Maintained by Cal MacLeod (H1) and Owen "Ollie" Halvorsen's autonomous *Sweeper-Actual* dust-wiper bots (H3).

#### C. Sabatier ISRU Propellant & Cryogenic Storage Plant (Option A4 Pad-Side Depot)
- **Placement (Live Synced):** Center **`(+100.0, 0, +310.0)`** — **`280.8 m` from `H6` wall** (passes full 20%-TNT `282 m` NASA-STD-8719.12 Inhabited Building Distance!) and **`80.6 m` West of `Olympus_Landing_Pad (+180, +300)`**, shielded on its pad-facing East edge by a **`3.0 m`-tall compacted basalt-regolith blast/plume berm**! Paired with a dedicated **Pad-Side Micro-Rodwell (`+90.0, +316.0`)** feeding `44.2 L/sol` ice-melt, an **`~80 m` vacuum-jacketed twin cryo transfer manifold** to the Olympus Pad West rim (`+146.5, +300.0`), a **`26 m²` (`8.5 × 3.0 m`) Z-93 process rejection radiator wing** (alongside the `8.4 m²` ZBO wing), a mobile `200 bar` `N₂/Ar` COPV swap cradle, and a `352 m` armored `500 V DC` depot feeder!
- **Process Chemistry (`measured`, `SP-6107` pp. 190–193; `Drake_2010` p. 20; `BVAD` Table 4-85 p. 181):**
  - **Atmospheric Intake & CO₂ Cryo-Freezer / Micro-Channel Adsorption Pump:** Filters Martian dust and compresses `95.32% CO₂` atmosphere (`SP-6107` Table 3-20: `269.7 kg/d`, `4.1 kWe`; `Drake_2010` p. 20: micro-channel adsorption pump) while separating `N₂/Ar` buffer gases for hab pressurization (`8.7 kg/d`, `0.13 kWe`).
  - **Sabatier Reactor (`CO₂ + 4 H₂ → CH₄ + 2 H₂O`, 300–400 °C Ru/Ni catalyst)** paired with **H₂O Electrolyzer** (feeding water from the Ice Rodwell!) and **Solid-Oxide CO₂ Electrolyzer (SOEC)** (`2 CO₂ → 2 CO + O₂`, zirconia ceramic cells at `~800 °C`) to hit exact methalox rocket mixture ratio **O/F = 3.5 : 1** (`DRA 5.0`, `Drake_2010` p. 17; `SP-6107` p. 190).
  - **Production Scale (`measured`, `BVAD` Table 4-85):** `22.7–24.6 t/yr LOX`, `7.0 t/yr LCH₄`, plus `3.1 t/yr` life-support water/buffer gas; chemical plant hardware mass `1.7–2.2 t`, steady power `30–51 kWe` (`~80 kWe` full rate).
- **Physical Anatomy & Dimensions (`fitted`/`assumed`):**
  - **ISRU Chemical Processing Skid:** `4.5 m × 2.8 m × 2.6 m` open-frame modular pallet with cylindrical insulated SOEC/Sabatier reactor drums, multi-stage scroll compressor, HEPA/cyclone dust intake louver, and `CO` exhaust vent stack (`3.5 m` high).
  - **Cryogenic Storage Tank Farm (MLI-Wrapped):**
    - `2 ×` **LOX Spheres** (`2.6 m` diameter each, `~9.2 m³` = `~10.5 t LOX` per sphere at `1,141 kg/m³`, `90 K` — gold/silver multi-layer insulation + white sun-shield shell on tripod legs, total `~21 t` capacity).
    - `1 ×` **LCH₄ Cylinder/Sphere** (`2.6 m` dia × `4.2 m` horizontal bullet or `3.0 m` sphere, `~16.5 m³` = `~7.0 t LCH₄` at `423 kg/m³`, `111 K`).
    - `2 ×` **N₂/Ar Buffer Gas High-Pressure COPV Cylinders** (`0.8 m` dia × `2.4 m` vertical rack).
  - **Zero-Boil-Off (ZBO) Cryocooler & Vertical Heat-Rejection Radiator:** `3.6 kWe` pulse-tube cryocooler skid (`SP-6107` Table 3-20) paired with a `4.0 m × 2.0 m` matte-white vertical radiator fin panel (`BVAD` Table 3-19).

#### D. Subsurface Glacial Ice Extraction Rig (Rodwell / Thermal Drill) & H1 External Utilities
- **Placement (Live Synced):** Primary outpost Rodwell at **`(-72.0, 0, +8.0)`** (`~31 m` west of H1's Water-Reclamation bulkhead at `(-41.3, +4.0)`), paired with **`H1_Perchlorate_Brine_Skid (-45.5, +4.0)`** (heated RO reject brine evaporator + 4 sealed `ClO₄⁻` salt-cake hazmat drums + matching `N₂/Ar` COPV docking bay at `(-45.5, +0.8)`) and **Block 1 External Habitat Thermal Radiator Arrays (`109 m²` planform total)** along the South utility corridor at **`H1 (-30, -14.5)`, `H2 (0, -14.5)`, `H3 (+30, -14.5)`**.
- **Engineering Principle (`assumed`, Rodriguez Well / Antarctic South Pole Station heritage adapted for Mars):**
  - Drills a `0.20 m` cased borehole through the `0.6 m` dry regolith overburden and `~4–8 m` into the buried glacial ice sheet, then circulates heated water/glycol through a closed downhole heat-exchange loop to melt a submerged cavern ("Rodwell pool", `~2–3 m` diameter) capped by natural ice/overburden so liquid water never boils into Mars's `8.75 mbar` atmosphere (above water's `6.1 mbar` triple point, yet cold-boiling/sublimating if exposed to dry air!).
  - **Production:** `~200–300 L/sol` raw meltwater (`~8–12 kWe` melt + trace heat), pumped via an **insulated, foil-wrapped, heat-traced `50 mm` stainless pipe** on low `0.6 m` A-frame stanchions (`27 m` run from `x = -68` to H1 west bulkhead at `x = -41.3, z = +4.0`) directly into Mateo Delgado's RO/DI filtration & Tessa Lindholm's perchlorate assay manifold!
- **Dimensions:** `4.2 m × 3.2 m` skid frame, **`5.8 m` tall lattice drill mast** with rotary auger/thermal stem, `1,500 L` insulated intermediate melt buffer tank (`1.2 m` dia × `1.6 m` vertical drum), glycol heater box, and hose reel (`assumed`).

#### E. Heavy Construction Fleet Yard (Autonomous Excavator + Retired 3D-Printer Gantry)
- **Placement:** `(-50, 0, -26)`, occupying `x ∈ [-60, -42]`, `z ∈ [-34, -18]` (north-west behind H1, adjacent to Nadya Koroleva's H1 Machine Shop & Cal MacLeod's heavy-ops domain).
- **Narrative & Engineering Authenticity (`CREW_AND_OUTPOST_BIBLE.md` §1):** Hab 1 arrived in the prior staging window, excavated all three hab basements and the `2.5 m` FSP reactor pits, piled the radiation berms, sintered Martian basalt bricks for the circular tunnels, and 3D-printed all three 2-story lavacrete shells (`22.6 m × 11.2 m` outer footprint). Showing the **real construction machinery parked and weathered in Mars dust** instantly grounds the outpost's physical history!
- **Assets & Dimensions (`assumed`):**
  - **Autonomous Regolith Excavator / Earthmover (RASSOR / Chariot-Heavy Class):** `4.4 m L × 2.5 m W × 2.1 m H`, 4 heavy wire-mesh/grouser wheels, counter-rotating front/rear regolith bucket drums (low reaction-force digging in `0.38 g`!) plus articulated rear trenching backhoe arm and front dozer blade; matte safety-ochre/titanium finish heavily dusted with reddish regolith.
  - **Retired 3D-Printer Lavacrete Gantry / Truss Sled (Disassembled / Stowed):** Stacked triangular aluminum truss rail sections (`12 m` long × `1.4 m` wide sled stack), `1.8 m` dia regolith-binder hopper silo, and articulated concrete-extrusion print head resting on a maintenance cradle — unmistakably the ICON/CHAPEA-lineage hardware that printed H1, H2, and H3.

#### F. Pressurized Mars Surface Rover (SEV / DRA 5.0-Class) & Utility Cart
- **Placement:**
  - **Pressurized Rover (`SEV-1`):** `(-14, 0, +24)`, angled `25°` SW on the graded front EVA apron between H1 and H2 airlocks, tethered to a `1.4 m` tall `10 kW` **Rover Charging & Umbilical Bollard** at `(-18, 0, +20)`.
  - **Unpressurized Utility Cart & Trailer (`LRV / Core-Drill Trailer`):** `(+14, 0, +22)` between H2 and H3 airlocks (`Drake_2010` p. 18: *"Drill equipment would be moved to the site, most likely on a trailer that is pulled by either the unpressurized or robotic rovers"*).
- **Pressurized Rover Specs (`measured` / `assumed`, `Drake_2010` pp. 11, 20–21; `SP-6107` p. 195):**
  - **Crew & Endurance:** Nominal `2 crew` (`4` contingency), **`100 km` sortie radius (`130 km` odometer with 30% trafficability factor)**, **`14-sol` endurance**, `3 km/h` nominal traverse speed (`5 h/day` daylight driving).
  - **Dimensions:** **`5.2 m L × 3.0 m W × 3.1 m H`** (NASA Space Exploration Vehicle / MMSEV class).
  - **Anatomy:** 6-wheel active-suspension chassis (`1.0 m` dia titanium mesh wheels, `360°` crab steering), forward-sloped panoramic polycarbonate cockpit bubble for direct outcrop viewing, insulated white-ceramic/composite pressurized cabin (`~11 m³`), **twin rear EVA suitports** (rear-entry dust-mitigating docking plates so crew step straight from shirtsleeve cabin into external suits without bringing perchlorate dust indoors!), overhead sample/tool carrier rack, dual front robotic manipulator arms (`SP-6107` p. 195), stereo nav mastcam (`+0.8 m` above roof), and low-profile UHF/Ka-band whip + patch antenna.

#### G. Deep-Space Comms, Optical Lasercomm & Meteorological Yard (East / Hab 3)
- **Placement:** East of H3 (`x = +48` to `+66 m`), short low-loss fiber/coax runs directly into H3's RF, Optics & Compute Vault (Priya Subramanian & Lin Mei-Hua's domain).
- **Assets & Dimensions:**
  1. **Deep-Space Optical Lasercomm Terminal (`DSOC`-class, `x = +52, z = +18`):** `0.6 m` aperture near-IR (`1,550 nm` downlink / `1,064 nm` beacon) Cassegrain optical telescope inside a `1.8 m` dia slotted protective dust-shutter dome mounted on a vibration-isolated `2.2 m` tall sintered-regolith pier (`total height 4.0 m`). Delivers **`10–100+ Mbps`** to Mars relay orbiters / Earth at opposition, carrying H2's TIST agronomy telemetry & HD imagery (`assumed`, Mars-scaled from NASA DSOC / `ADD Rev B` §3.4.7.1).
  2. **2.5 m Ka-Band High-Gain Parabolic Dish (`x = +62, z = +12`):** `2.5 m` diameter solid/mesh composite reflector on a `3.2 m` azimuth-elevation tripod pedestal (`total height 5.2 m`), dual X/Ka-band (`8.4 / 32 GHz`) transceiver box at base — all-weather dust-storm fallback when `τ > 2` attenuates the `1,550 nm` optical laser link (`assumed`, DSN standard).
  3. **6 m Meteorological & Boundary-Layer Mast (`x = +66, z = -14`):** Upwind/isolated from hab thermal plumes (`~25 m` east-rear of H3). `6.0 m` open triangular lattice mast guyed to regolith anchors, carrying boom arms at `1.5 m`, `3.0 m`, and `6.0 m`: 3D ultrasonic wind anemometer, precision `5–15 mbar` barometer, upward/downward pyranometer + sky-camera optical-depth ($\tau$) radiometer, dust-deposition witness coupon, and **atmospheric electric-field mill** (`Drake_2010` p. 5: monitoring frictional electrostatic charging in dust devils & storms!).
  4. **Autonomous Bot Charging Dock (`x = +48, z = +4`):** `4.0 × 2.5 m` sintered-brick pad with 3 inductive/contact charging stalls and a small dust-canopy roof for Devon Kowalski's exterior fleet (*Gopher-2* ice scout, *Sweeper-Actual* solar wiper, and advanced *Ingenuity*-class rotorcraft scout per `ADD Rev B` Table 3-32 p. 174!).
  5. **Exterior Irradiance / Optical-Depth & Regolith Calibration Post (`x = +2, z = +14`):** `1.6 m` tripod right outside H2's `+Z` airlock — provides an immediate, grounded 2-minute EVA interaction (wiping dust off Mei's PAR/$\tau$ sensor or scooping a basaltic regolith core for Tessa/Keiko per `CREW_AND_OUTPOST_BIBLE.md` §6B).

---

## 4. Arrival Date, Synodic Calendar & Orbital Ephemeris Anchor (`mars_clock.gd`)

### 4.1 Mission Epoch & Type-I 2037–2040 Transfer Window

Earth–Mars launch opportunities repeat every synodic period of **`779.94 Earth days` (`759.07 sols`, `~25.6 months`)** (`Drake_2010` p. 12: *"approximately every 2.1 years"*). NASA DRA 5.0 specifically analyzed the **2035 cargo pre-deploy / 2037 crew arrival** opportunity (`Drake_2010` Fig. 4, p. 13: 2035 pre-deploy cargo + 2037 fast ~174–210 day Type-I crew transfer).

| Ephemeris Anchor Parameter | Exact Value | Provenance | Derivation / Source |
| --- | --- | --- | --- |
| **Hab 2 & Hab 3 Arrival Epoch (Sol 1 Anchor)** | **`2037-12-17 12:00:00 UTC`** | `assumed` | Real Type-I fast arrival (~180 d after ~June 2037 Earth TMI; Hab 1 pre-deployed on 2035 window) |
| **Julian Date (`JD_UTC`)** | **`2465410.000000`** | `measured` | Exact Gregorian → Julian Date conversion for `2037-12-17 12:00:00 UTC` |
| **Terrestrial Time (`JD_TT`)** | **`2465410.000833`** ($\Delta T \approx 72\text{ s}$) | `fitted` | $\Delta T = \text{TT} - \text{UTC} \approx 69.184\text{ s} + \sim 3\text{ s}$ extrapolated to 2037 |
| **Mars Sol Date (`MSD`)** | **`58285.65241`** | `fitted` | NASA Mars24 / Allison & McEwen (2000): $(\text{JD}_{\text{TT}} - 2405522.0028779) / 1.0274912517$ |
| **Coordinated Mars Time (`MTC`, Prime Meridian)** | **`15:39:29`** (`15.658 h`) | `fitted` | $(\text{MSD} \bmod 1) \times 24$ |
| **Arcadia Local Mean Solar Time (`LMST`, 202.1° E)** | **`05:07:52`** (`5.131 h`) | `fitted` | $(\text{MTC} + 202.1 / 15) \bmod 24$ |
| **Equation of Time (`EoT`) at Arrival** | **`−11.92°` (`−47.7 Mars-min`)** | `fitted` | Allison & McEwen (2000) Eq. 20 at $L_s = 346.89°$ |
| **Arcadia Local True Solar Time (`LTST`) at Epoch** | **`04:20:13`** (`4.337 h` — predawn!) | `fitted` | $\text{LMST} + \text{EoT}/15$ *(Note: Game starts playable morning at Sol 1 `09:00` local = `~4.66 Mars-h` after epoch, i.e. `2037-12-17 16:47 UTC`!)* |
| **Mars Mean Anomaly ($M$) at Arrival** | **`84.935°`** | `fitted` | Allison & McEwen (2000) Eq. 16 |
| **Areocentric Solar Longitude ($L_s$) at Arrival** | **`346.89°`** | `fitted` | Allison & McEwen (2000) Eq. 19 (`346.889°`) |
| **Northern Hemisphere Season at Arrival** | **Late Northern Winter** (`13.1°` / **~26 sols before Northern Vernal Equinox `L_s = 0°`**) | `fitted` | Clear, crisp post-dust-storm late winter transitioning immediately into calm Northern Spring! |
| **Mars Heliocentric Distance ($r_M$) at Arrival** | **`1.5244 AU`** (`228.05 Mkm`) | `fitted` | Near mean orbital radius (`a = 1.52368 AU`) |
| **Solar Declination ($\delta_\odot$) at Arrival** | **`−5.54°`** | `fitted` | $\arcsin(\sin 25.1919° \sin 346.89°)$ |
| **Next Earth Synodic Shipment Arrival** | **`~2040-02-05` (Sol `~760`, `+780 Earth days`)** | `fitted` | `+1` Earth–Mars synodic period (`779.94 d = 759.07 sols`), locking `D-004` (`~26 months / 760–780 sols`)! |

### 4.2 Martian Tropical Year & Seasonal Day-Length Swing at `39.8° N`

- **Mean Solar Day (1 Sol):** **`88,775.244 s`** = **`24h 39m 35.244s`** = **`1,479.587 Earth min`** (`measured`, Allison & McEwen 2000; note Mars's **sidereal rotation period** is `88,642.663 s` = `24h 37m 22.663s` = `1,477.38 min`).
- **Martian Tropical Year:** **`668.5991 sols`** (`686.980 Earth days`). Because of Mars's high orbital eccentricity ($e = 0.09340$), seasons are asymmetric: Northern Spring (`193.3 sols`) and Summer (`178.6 sols`) are **~75 sols longer** than Northern Autumn (`142.7 sols`) and Winter (`154.0 sols`)!
- **Axial Obliquity ($\varepsilon$):** **`25.1919°`** (`measured`, IAU/JPL).

| Martian Seasonal Milestone | $L_s$ (°) | Approx. Outpost Sol (Yr 1 / Yr 2) | Heliocentric $r$ (AU) | Solar Decl. $\delta_\odot$ (°) | Noon Sun Elev. at `39.8° N` (°) | Daylight Length (Earth h) | Daylight Length (Mars-h / 24) | TOA Solar Flux (W/m²) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Arrival (`2037-12-17`)** | `346.9°` | **Sol 1** | `1.524` | `−5.54°` | **`44.7°`** | **`11.69 h`** | `11.38 Mh` | `585` |
| **N. Vernal Equinox** | `0.0°` | **Sol 26** / `695` | `1.558` | `0.00°` | **`50.2°`** | **`12.33 h`** | `12.00 Mh` | `561` |
| **Aphelion (Farthest from Sun)** | `71.0°` | **Sol 177** | `1.666` | `+23.73°` | **`73.9°`** | **`15.27 h`** | `14.86 Mh` | `490` |
| **N. Summer Solstice (Longest Sol)** | `90.0°` | **Sol 219** | `1.657` | `+25.19°` | **`75.4°`** | **`15.49 h`** | `15.08 Mh` | `496` |
| **N. Autumnal Equinox (Dust Season Onset)** | `180.0°` | **Sol 398** | `1.466` | `0.00°` | **`50.2°`** | **`12.33 h`** | `12.00 Mh` | `634` |
| **Perihelion (Peak Dust Storm Risk)** | `251.0°` | **Sol 513** | `1.381` | `−23.73°` | **`26.5°`** | **`9.39 h`** | `9.14 Mh` | `713` |
| **N. Winter Solstice (Shortest Sol)** | `270.0°` | **Sol 541** | `1.388` | `−25.19°` | **`25.0°`** | **`9.17 h`** | `8.92 Mh` | `707` |

> **Day-Length Swing at `39.8° N`:** Daylight swings by **`6.32 Earth hours`** across the Martian year — from **`9.17 h`** (winter solstice, sun scraping `25.0°` high in the South) to **`15.49 h`** (summer solstice, sun climbing `75.4°` overhead)!

> **HiRISE Site Sync (`DTEEC_035690_2240_035189_2240_A01`, `43.82184° N, 206.18077° E`, MOLA `−3,927.365 m`):**  
> With `mars_clock.gd` synced to the real NASA MRO HiRISE landing site (`+4.02°` north of the initial `39.8° N` study baseline), the live in-engine ephemeris (`1477.0 min` game sol, right-handed SO(3) `North = +Z, South = −Z, East = −X, West = +X`) produces:
> - **Sol 1 Arrival (`2037-12-17`, $L_s = 346.91°$):** Noon sun elevation **`40.65°`**, daylight **`11.58 h`** (apparent noon `13.12 h`, sunrise `7.33 h`, sunset `18.91 h` LMST).
> - **Equinoxes ($L_s = 0° / 180°$):** Noon sun elevation **`46.18°`**, daylight **`12.31 h`** (`12.33 Earth h`).
> - **Northern Summer Solstice ($L_s = 90°$, Sol 219):** Noon sun elevation **`71.37°`**, daylight **`15.98 h`** (`16.01 Earth h`; `4.07–20.05 h` LMST).
> - **Northern Winter Solstice ($L_s = 270°$, Sol 541):** Noon sun elevation **`20.99°`**, daylight **`8.64 h`** (`8.65 Earth h`; `8.21–16.85 h` LMST) — a **`7.34 h`** annual daylight swing.
> - **Moons & Polar Altitude:** Mars North Celestial Pole sits at **`43.82184°`** elevation due North (`+Z`, Cygnus $l = 93.19°, b = +3.27°$); **Phobos** rises West (`+X`) and sets East (`−X`) with topocentric south-meridian peak elevation **`26.81°`** on Sol 1 transit (`~27.4°` equatorial mean, up to `~28.5°` at $+1.08°$ inclination; `3.53 h` pass); **Deimos** rises East (`−X`) and sets West (`+X`) peaking at **`40.6°`** (`2.32 sols` above horizon).

### 4.3 Earth–Mars Communication & Sky Milestones (2037–2040 Alpha Window)

Computed from JPL J2000 Keplerian elements (`fitted`; matches `DRA 5.0` Table 1 `6.3–44.5 min` RTT and `ADD Rev B` §3.4.7.1 `up to 22 min` OWLT + `~2-week` solar conjunction blackout):

| Mission Event | UTC Date | Outpost Sol | Earth–Mars Distance | One-Way Light Time (OWLT) | Earth Sky Elongation from Sun | Operational / Narrative Meaning |
| --- | --- | --- | --- | --- | --- | --- |
| *Pre-Arrival Opposition* | `2037-11-11` | *Sol −34* | `0.494 AU` (`73.9 Mkm`) | `4.11 min` | — | Crew on final 36-day approach |
| **Outpost Arrival (Sol 1)** | **`2037-12-17`** | **Sol 1** | **`0.613 AU`** (`91.7 Mkm`) | **`5.10 min`** | **`22.0° W` (Morning Star)** | Crisp low-latency TIST commissioning link; bright blue-white Earth rises before sunrise! |
| **Greatest Western Elongation** | **`2038-02-24`** | **Sol 68** | `1.13 AU` (`169 Mkm`) | `9.4 min` | **`38.0° W` (Morning Star)** | Earth peaks high in the predawn eastern sky (`mag ≈ −2.1`) |
| **Solar Conjunction Blackout (`< 2° SEP`)** | **`2038-10-22` → `2038-11-10`** | **Sol 302–321** | `2.57 AU` (`385 Mkm`) | **`21.38 min`** | **`< 2.0°` (Min `0.14°` on `2038-11-01`, Sol 312)** | **20-Earth-day direct Earth comms blackout!** Zero TIST uplinks; Hab 3 DTN queues store-and-forward locally (`ADD Rev B` p. 191) |
| **Greatest Eastern Elongation** | **`2039-09-08`** | **Sol 614** | `1.211 AU` (`181 Mkm`) | `10.08 min` | **`43.3° E` (Evening Star)** | Earth gleams dramatically in the western sunset twilight (`mag ≈ −2.3`) |
| **Next Opposition** | **`2039-12-28`** | **Sol 722** | `0.611 AU` (`91.4 Mkm`) | `5.08 min` | `4.5° E` | Wave-3 cargo convoy on final approach |
| **Wave-3 Resupply Arrival** | **`~2040-02-05`** | **Sol ~760** | `~0.75 AU` | `~6.2 min` | Morning/Twilight | End of Alpha ~26-month window (`D-004`) |

### 4.4 Exact Orbital Constants for Sky Rendering (`Earth`, `Phobos`, `Deimos`)

All constants below are IAU / JPL standard values (`measured`) with `39.8° N` visibility geometry derived (`fitted`):

| Body | Semi-Major Axis ($a$) | Eccentricity ($e$) | Inclination ($i$) | Sidereal Orbital Period | Apparent Synodic Period on Mars | Rise → Set Direction | Max Elevation at `39.8° N` | Slant Range at Meridian | Apparent Angular Diameter | Above-Horizon Duration / Pass | Peak Visual Mag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Sun** | `1.523679 AU` (Mars) | `0.09340` | `25.1919°` (obliq.) | `686.980 d` | `24.6598 h` (`1 Sol`) | **East → West** | `25.0°` (win) – `75.4°` (sum) | `1.38–1.67 AU` | `19.2'–23.2'` (`~0.35°` dia) | `9.17–15.49 h` | `−25.6` |
| **Earth** | `1.000003 AU` | `0.01671` | `1.85°` (rel. Mars) | `365.256 d` | `779.94 d` synodic | **East → West** (tracks Sun ±47°) | Up to `~75°` (in twilight/day) | `0.49–2.57 AU` | `0.11'–0.59'` (star-like blue point + Moon `~15'` away!) | Diurnal with Sun ±3 h | `−2.5` to `−1.0` |
| **Phobos** | **`9,376.0 km`** | `0.0151` | `1.08°` (to Mars eq.) | **`7.65384 h`** | **`+11.106 h`** (~2.2×/sol!) | **WEST → EAST** *(orbits faster than Mars spins!)* | **`32.4°`** (South meridian) | **`7,111 km`** | **`10.9'`** (`~0.18°`, `1/3` Earth Moon; `26.8 × 22.4 × 18.4 km`) | **`3.82 h`** per pass | `−8.5` to `−9.5` (full) |
| **Deimos** | **`23,463.2 km`** | `0.0002` | `1.79°` (to Mars eq.) | **`30.3124 h`** | **`−131.19 h`** (`~5.32 sols`) | **East → West** *(creeps very slowly)* | **`44.3°`** (South meridian) | **`20,972 km`** | **`2.03'`** (`~0.034°`, bright tiny disc; `15 × 12.2 × 10.4 km`) | **`57.69 h`** (`2.34 sols`!) | `−0.1` to `−0.5` (full) |

### 4.5 Implementation Notes for `game/scripts/world/mars_clock.gd` & `mars_sky.gdshader`

Wave 2 engineers upgrading `mars_clock.gd` should apply four targeted realism fixes:
1. **Update Site Latitude:** Change `lat := deg_to_rad(28.0)` (`mars_clock.gd` line 135) and `site_latitude_rad = 0.488692` (`mars_sky.gdshader` line 10) to **`39.8° N` (`0.694641 rad`)**.
2. **Add Live Seasonal Solar Longitude $L_s(\text{sol})$ & Declination $\delta_\odot(L_s)$:**
   - Advance `jd_tt = 2465410.000833 + ((sol - 1) + frac) * 1.0274912517`, compute `M`, `Ls` (Allison & McEwen 2000), and $\delta_\odot = \arcsin(\sin 25.1919° \sin L_s)$.
   - Replace the equinox-only elevation formula `cos(lat) * cos(hour_angle)` with the exact spherical astronomy equation:
     $$\sin(\text{elev}) = \sin\phi \sin\delta_\odot + \cos\phi \cos\delta_\odot \cos H$$
     so winter sols genuinely shorten to `9.17 h` (sun peaking at `25°`) and summer sols lengthen to `15.49 h` (sun peaking at `75.4°`)!
3. **Sol Length Precision Note:** `mars_clock.gd` currently uses `DEFAULT_SOL_LENGTH_MINUTES = 1477.0` (`24h 37m`, which is Mars's **sidereal** day, locked for UI bunk-skip intervals in `D-019`). Mars's true **mean solar day** is `1,479.587 min` (`24h 39m 35.2s`). Keep `1477` or update to `1479.6` (`24h 39m`) with director sign-off, but **always** drive ephemeris `JD_TT` using `1.0274912517 Earth days/sol` (`88,775.244 s`) so seasons, Earth conjunction (`Sol 312`), and Wave-3 resupply (`Sol 760`) never drift!
4. **Coordinate Handedness Audit (`±Z`):** `mars_clock.gd` (line 145) and `mars_sky.gdshader` (lines 70–72) currently place **South at `-Z`** and **North at `+Z`** while placing **East at `+X`** and **West at `-X`**. Because `+X × +Y = +Z`, a physically right-handed East-Up-South compass would put **South at `+Z`** and **North at `-Z`**. Wave 2 must either:
   - *(Option A — Zero-breakage)* Keep `-Z = South` in `mars_clock.gd` / `mars_sky.gdshader` and tilt the ROSA solar panels toward **`-Z`** so they physically face the midday sun in-engine, **OR**
   - *(Option B — Astronomically right-handed)* Flip `sun_dir.z` and `u_merid.z`/`u_pole.z` signs so `+Z = South` (matching the `+Z` airlocks facing warm southern daylight and ROSA panels facing `+Z`!). **Option B is strongly recommended** if `mars_sky.gdshader` is updated in Wave 2 — just verify `u_east × u_pole` handedness so stars and Phobos travel in the right compass directions!

---

## 5. Primary Sources Cited (Repository Library)

- **NASA (2024).** *Mars Surface Power Technology Decision* (2024 Moon to Mars Architecture Concept Review). `research/03-nasa-colonization-architecture/NASA_2024_Mars_Surface_Power_Technology_Decision.pdf` (pp. 1–5).
- **NASA (2024).** *Moon to Mars Architecture Definition Document*, ESDMD-001, Rev. B. `research/03-nasa-colonization-architecture/NASA_ESDMD-001_ADD_RevB_Moon_to_Mars.pdf` (§2.4.3.1 pp. 56–57; §3.4 pp. 164–196; Table 3-32 p. 174).
- **Drake, B. G. (ed.) (2008).** *Mars Design Reference Architecture 5.0 Study Executive Summary*. NTRS 20090010571. `research/03-nasa-colonization-architecture/Drake_2008_DRA5_Executive_Summary.pdf` (pp. 6, 25–34, 44–46).
- **Drake, B. G. (ed.) (2009).** *Human Exploration of Mars Design Reference Architecture 5.0*. NASA/SP-2009-566. `research/03-nasa-colonization-architecture/Drake_2009_NASA-SP-2009-566_DRA5.pdf` (pp. 8–22).
- **Drake, B. G., Hoffman, S. J., & Beaty, D. W. (2010).** *Human Exploration of Mars Design Reference Architecture 5.0*. IEEE / NTRS 20090040343. `research/03-nasa-colonization-architecture/Drake_2010_IEEE_DRA5_Summary_Paper.pdf` (pp. 5, 11–23).
- **Hoffman, S. J., & Kaplan, D. I. (eds.) (1997).** *Human Exploration of Mars: The Reference Mission of the NASA Mars Exploration Study Team*. NASA/SP-6107. `research/03-nasa-colonization-architecture/Hoffman_Kaplan_1997_NASA-SP-6107_Mars_Reference_Mission.pdf` (pp. 134–136, 184, 190–195, 199–202).
- **Ewert, M. K., et al. (2022).** *Life Support Baseline Values and Assumptions Document (BVAD)*, Rev. 2. NASA/TP-2015-218570-REV2. `research/02-life-support-esm-reliability/Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf` (Tables 3-2, 3-4, 3-15, 3-16, 3-19, 4-85; pp. 36–56, 179–182).
- **Piqueux, S., et al. (2019).** *Widespread Shallow Water Ice on Mars at High and Mid Latitudes*. 9th International Conference on Mars, LPI Contrib. No. 2089, Abstract 6027. `research/05-mars-geology-surveys/Piqueux_2019_9thMars_Shallow_Water_Ice.pdf` (pp. 1–2).
- **Tanaka, K. L., et al. (2014).** *Geologic Map of Mars — Description of Map Units & Pamphlet*. USGS SIM 3292. `research/05-mars-geology-surveys/Tanaka_2014_USGS-SIM-3292_Description_of_Map_Units.pdf` (p. 1) & `Tanaka_2014_USGS-SIM-3292_Geologic_Map_of_Mars_Pamphlet.pdf` (pp. 7, 19, 45).
- **Ehlmann, B. L., & Edwards, C. S. (2014).** *Mineralogy of the Martian Surface*. Annual Review of Earth and Planetary Sciences. `research/05-mars-geology-surveys/Ehlmann_Edwards_2014_Mineralogy_of_the_Martian_Surface.pdf` (p. 6).
- **Cannon, K. M., et al. (2019) & Exolith Lab (2021).** *Mars Global Simulant MGS-1 Fact Sheet*. `research/04-martian-regolith-simulants-chemistry/Cannon_2021_MGS-1_Fact_Sheet.pdf`.
- **Hecht, M. H., et al. (2009).** *Perchlorate in Martian Soil: Evidence and Implications*. LPSC XL, 2420. `research/04-martian-regolith-simulants-chemistry/Hecht_2009_LPSC_Perchlorate_Martian_Soil.pdf`.
