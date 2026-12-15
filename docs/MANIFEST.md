# Arcadia Planitia Outpost — Master Cargo & Hardware Manifest

> **Single Source of Truth:** [`docs/MANIFEST.csv`](MANIFEST.csv)  
> **Governance Status:** **MANDATORY REFERENCE** for all Watney Protocol agents (`docs/AGENT_GUIDE.md`).  
> **Rule:** **IFF** an agent adds, modifies, or proposes *any* surface or interior hardware/item in the game — from a nuclear reactor or bulldozer down to a microwave, hardcover book, or jug of plant nutrients — it **MUST** be verified against the per-ship `100,000 kg` Mars-surface mass cap and logged in [`docs/MANIFEST.csv`](MANIFEST.csv) with `ship_no`, real-world `launch_date_utc`, `arrival_date_utc`, mass, and provenance (`docs/PROVENANCE.md`).

---

## 1. SpaceX Starship Mars-Surface Payload Baseline

Per director guidance and SpaceX public vehicle architecture documentation (SpaceX Mars / Starship V2–V3 Starbase technical updates, 2024–2025):

| Vehicle Parameter | Value | Provenance | Basis / Notes |
| --- | --- | --- | --- |
| **Launch & Landing System** | SpaceX **Starship V3** (Super Heavy + Ship, Raptor 3, LEO orbital propellant refilling) | `measured` | Official SpaceX Mars architecture (`spacex.com`; 2024–2025 Starbase V3 specs, ~124.4 m stacked) |
| **LEO Reusable Payload** | `100+ t` (`200+ t` orbital tanker / expendable context) | `measured` | SpaceX V3 fully reusable LEO baseline (V2 was ~35 t stepping stone; V3 restores 100+ t reusable) |
| **Mars-Surface Useful Payload Cap (Game Lock)** | **`100,000 kg` (100 metric tonnes)** per Starship | `measured` | SpaceX official baseline (`100+ t` to Mars surface with full LEO orbital refilling; V3/V4 aspirational stretch targets `150–200 t` are **not** assumed — `100 t` is our strict conservative planning ceiling!) |
| **Cadence Constraint (Alpha Era)** | **1 Starship per optimal Earth–Mars synodic transfer window** (~26 months) | `assumed` | Director governance lock for the early outpost campaign (`Ships 1–4` pre-Sol-1 + `Ship 5` Wave-3 resupply) |
| **ISRU & Vehicle Accounting Rule** | Local Martian materials (`in_situ_or_earth = ISRU`) and intact spacecraft dry structure (`Vehicle`) count as **`0 kg`** against the `100,000 kg` Earth cargo cap | `assumed` | Prevents double-counting local basalt lavacrete/sintered bricks/ice water or Starship's own dry hull while keeping them transparently inventoried |

---

## 2. Real-World Earth–Mars Synodic Transfer Calendar (2031–2040)

Optimal transfer windows were solved directly from JPL J2000 Keplerian planetary states via heliocentric Lambert optimization (`Δv_TMI` computed from 200 km circular LEO; Mars atmospheric entry `v_entry` computed assuming direct aerobraking/EDL).

**Why 4 Ships (`2031, 2033, 2035, 2037`) + 1 Planned Resupply (`2039/2040`) is the Physically Truthful Minimum:**
1. **Total Earth-launched mass across Ships 1–4 is `327,347.1 kg` (`327.35 t`)** — spanning `148` inventoried line items across Ships 1–5 (`140` Earth-launched, `7` ISRU-built, `1` parked Starship vehicle).
2. **Operational & mass sequencing:** Autonomous excavation (redundant pair of IPEx/RASSOR excavators), FSP-1/2 power, Rodwell ice, and ICON Project Olympus sintered-pad construction (**Ship 1**, `67.9 t`) must occur one synodic cycle *before* landing heavy Pad-Side Sabatier propellant production (`+100, +310`), Micro-Rodwell, `109 m²` Block 1 external habitat thermal radiators, Perchlorate Brine Evaporator, and 3-hab airlocks/decks (**Ship 2**, `86.4 t`); Sabatier propellant manufacturing and shell completion must occur *before* Hab 1's 4 Meridian foundation pioneers arrive with their central UPA/OGA/cistern core, H1 NOC SCADA/DTN cluster, H2 CHX dehumidifier, countermeasure gym, and pre-staged Block 2 construction kit (**Ship 3**, `83.2 t`); and Hab 2 + Hab 3's 8 commercial/research specialists (including the Player) plus Block 2's roof frames/liners/decks/utilidor arrive on **Sol 1 (`2037-12-17`)** aboard **Ship 4** (`89.9 t`), which remains **parked upright on the ICON Project Olympus Landing Pad at `(180.0, 0.40, 300.0)`**!

| Ship # | Window | Role | Launch (UTC) | Arrival (UTC) | TOF | Trajectory Class | $C_3$ ($\text{km}^2/\text{s}^2$) | $\Delta v_{\text{TMI}}$ (km/s) | $v_{\text{arr},\infty}$ (km/s) | Earth Cargo (kg) | Margin vs 100 t | % Cap |
| :---: | :---: | --- | :---: | :---: | :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Ship 1** | **2031** | Uncrewed Autonomous Site Prep, FSP-1/2 Power, ROSA, **2× IPEx Excavators**, 3D-Printer & Rodwell | `2031-01-05` | `2031-10-22` | `290 d` | Type II (216°) Min-Energy | `9.76` | `3.66` | `3.69` | **`67,900.0`** | `32,100.0` | **67.9%** |
| **Ship 2** | **2033** | Uncrewed FSP-3, Pad-Side Sabatier ISRU + Micro-Rodwell + Cryo Line, `109 m²` Hab Radiators, Brine Skid, `SEV-1` & 3-Hab Shells | `2033-04-13` | `2033-10-24` | `194 d` | Type I (146°) Min-Energy | `8.80` | `3.62` | `3.38` | **`86,354.0`** | `13,646.0` | **86.4%** |
| **Ship 3** | **2035** | **Crewed Wave 1 (H1 — 4 Meridian Pioneers):** H1 Full Interior + NOC SCADA/Gym, Central UPA/OGA/Cisterns, H2 CHX, Comms, Block 2 Kit | `2035-06-24` | `2036-01-09` | `199 d` | Type I (149°) Min-Energy | `10.23` | `3.68` | `2.66` | **`83,153.1`** | `16,846.9` | **83.2%** |
| **Ship 4** | **2037** | **Crewed Wave 2 (H2+H3 — 8 Commercial Specialists incl. Player, Sol 1):** H2/H3 Labs & Interiors, Hydro Lab, Block 2 Roofs/Utilidor *(Parked on Olympus Pad)* | `2037-06-25` | **`2037-12-17`** *(Sol 1)* | `175 d` | Fast Type I (158°) Crew Transit* | `50.73` | `5.33` | `6.15` *(v_entry 7.94)* | **`89,939.9`** | `10,060.1` | **89.9%** |
| **Ship 5** | **2039** | **Planned Wave 3 Resupply (End of Alpha):** Sustenance, TIST Greenhouse, `FSP-4/5` (`200 kWe`), Block 2 Sub/Radiators/ECLSS | `2039-10-05` | `2040-05-22` *(Sol 864)* | `230 d` | Type I (Fast Cargo)** | `19.40` | `4.07` | `3.30` | `79,100.0` *(reserved)* | `20,900.0` *(open)* | **79.1%** |

> **\*Orbital Mechanics Note on Ship 4 (`2037-12-17` Sol 1 Anchor):** The minimum-energy 2037 cargo trajectory departs `2037-08-24` and arrives `2038-03-21` (`209 d`, `C3 = 17.36 km²/s²`, `Δv_TMI = 3.99 km/s`). To deliver the 8-person main science crew on our locked Sol 1 arrival date (`2037-12-17 00:00:00 UTC`, `JD 2465409.5`, `mars_clock.gd`) — 26 sols before Northern Vernal Equinox (`L_s = 346.9°`) while minimizing deep-space GCR exposure — Ship 4 executes a classic SpaceX **Fast Type-I Crew Transfer** (`2037-06-25 → 2037-12-17`, `175 d`, `v_entry = 7.94 km/s < 8.0 km/s` ceramic-tile corridor). Carrying an `89.9 t` payload gives Starship V3 comfortable propulsive margin (`>120 t` theoretical Tsiolkovsky capacity at `5.33 km/s` TMI + `0.85 km/s` landing reserve).  
> **\*\*2039/2040 Resupply Window:** Type-I fast cargo arrives `2040-05-22` (`Sol 864`, `230 d`, `Δv_TMI = 4.07 km/s`); an alternate minimum-energy Type-II cargo flight departs `2039-09-25` and arrives `2040-09-09` (`Sol 971`, `350 d`, `Δv_TMI = 3.77 km/s`).

---

## 3. Per-Ship Cargo Summary & Mission Evolution

### Ship 1 (`2031-01-05 → 2031-10-22`, Uncrewed — `67,900.0 kg` Earth Cargo, `21` Line Items)
- **Primary Power & Microgrid (`22,600 kg`):** `2 × 40 kWe` FSP Reactors (`FSP-1`, `FSP-2`), twin `500 V DC` PMAD skids, armored trunk conduit & beacons, `H1` Substation + `250 kWh` Li-ion BESS (`1,475 kg`, BVAD Table 3-16), and `320 m²` ROSA Solar Field (`4 × 80 m²` wings + MPPT skid) for initial autonomous boot-up.
- **Autonomous Construction & Water (`37,250 kg`):** **`2 × 2.85 t` (`5.7 t`) Redundant Pair of Autonomous NASA KSC IPEx/RASSOR Dual-End Spiral-Volute Regolith Excavators (`CON-EXC-01`, `D-027`)**, `12.5 t` Rail-Less 4-Pod Titanium Crawler Lavacrete 3D-Printer Gantry w/ Cantilevered Gold-MLI Mixer Silo & Passive Sand-Roller Support Wheel (`CON-PRT-01`, `D-029`), `1.85 t` Swappable 2.45 GHz Microwave Sintering Head / Brick Press (`CON-SINT-01`), `12.0 t` Earth-imported lavacrete binder/fiber Batch 1, `4.6 t` Ice Rodwell Rig + `600 kg` heat-traced meltwater pipe.
- **Precursor Comms, Bots & Offload (`5,400 kg`):** `6.0 m` Met/Dust/E-Field Mast, precursor UHF/X-band EDL beacons, autonomous bot fleet (*Gopher-2*, *Sweeper-Actual*, rotorcraft scout), offload crane & pallets.
- **Local ISRU Built (`0 kg` Earth mass):** Grades outpost pad, digs FSP pits & piles `3 ×` radiation berms (`~180 t` local basalt each), **3D-prints the `36 m`-radius ICON Project Olympus Sintered-Basalt Landing Pad & blast deflectors (`~950 t` local basalt)** before Ship 2 arrives, excavates all 3 hab basements, and begins printing H1's lavacrete shell.

### Ship 2 (`2033-04-13 → 2033-10-24`, Uncrewed — `86,354.0 kg` Earth Cargo, `25` Line Items)
- **First Landing on the ICON Project Olympus Pad!**
- **Full Power, Pad-Side Sabatier Depot (`+100, +310`) & Micro-Rodwell (`+90, +316`) (`21,580 kg`):** `FSP-3` (`40 kWe`, completing `120 kWe` N+1 power), `2.2 t` Sabatier/SOEC/CO₂-Freezer Skid, `2 × 2.6 m` Gold-MLI LOX spheres (`3.4 t`), `2.6 × 4.4 m` Silver-MLI LCH₄ tank (`2.8 t`), `N₂/Ar` buffer COPVs (`1.1 t`), `3.6 kWe` ZBO Cryocooler + Z-93 wing (`1.1 t`), **`26 m²` Z-93 Process Radiator + `80 m` Vacuum-Jacketed Cryo Pad Manifold + `352 m` `500 V DC` HVDC Feeder (`2.03 t`, `ISRU-DEP-01`)**, and **Dedicated Pad-Side Micro-Rodwell (`1.2 t`, `WTR-MROD-01`)** shielded by a `3.0 m` East blast berm (`281 m` from H6 — meets full 20%-TNT NASA IBD!).
- **Block 1 External Thermal, Hazmat & Tunnel Utility Backbone (`5,270 kg`):** **`109 m²` Block 1 South-Corridor Silver-Teflon External Thermal Radiator Arrays (`3.9 t`, `HAB-RAD-01`: `H1 45 m²`, `H2 25 m²`, `H3 39 m²`)**, **Exterior Perchlorate RO Brine Evaporator & 4× Sealed Salt-Cake Drums (`420 kg`, `WTR-BRN-01` at `(-45.5, +4.0)`)**, and **Block 1 Pressurized Brick-Tunnel Utility Chases (`950 kg`, `HAB-TUN-01`)**.
- **Surface Mobility (`7,630 kg`):** `6.2 t` Pressurized Mars Rover `SEV-1` (`-17.5, +16.0`, 6× unified Ti spring-mesh wheels, twin rear suitports) + `280 kg` charging bollard (`-21.0, +14.2`) + `1.15 t` 4-Wheel Modular EV Utility Tractor & Core-Drill/COPV Trailer w/ Autonomous AprilTag/V-Funnel 48V Dry-Mate Coupler & Motorized Drop-Leg Jack (`+15.5, +16.0`, `D-029`).
- **3-Hab Structural Core Fitout (`47,374 kg`):** `10.0 t` Lavacrete Binder Batch 2 (finishes H2, H3 & brick tunnels), `3 ×` Prefab Titanium EVA Airlocks (`10.8 t`), `3 ×` Airtight Pressure Liners (`9.6 t`), `3 ×` Structural Inter-Floor Decks (`10.2 t`), `3 ×` Steel Ship's Stairs (`2.16 t`), `7 ×` Pressure Hatches (`1.16 t`), `33 ×` Interior Sliding Doors (`1.82 t`), `12 ×` Hygiene Stall Dividers (`504 kg`), and full 3-hab LED lighting & switchgear (`1.14 t`).

### Ship 3 (`2035-06-24 → 2036-01-09`, Crewed Wave 1 — `83,153.1 kg` Earth Cargo, `39` Line Items)
- **Hab 1 Advance Pioneers (`6,800 kg`):** 4 Meridian Foundation Staff (*Nadya Koroleva, Dr. Samira Al-Mansoor, Mateo Delgado, Cal MacLeod*), 199-day transit cabin/consumables (`5.6 t`), `6 ×` Mars EVA suits (`720 kg`).
- **3-Hab Core MEP/ECLSS, Central H1 B-02 Utilities & Specialized Bays (`26,900 kg`):** Under-Stair MEP cores (`3 × 1.45 t`), Core Hab ECLSS (`3 × 2.4 t`), H1 Central RO/Perchlorate Water Core (`1.6 t`), **H1 Central UPA/BPA Urine Distiller & Fecal HMC (`920 kg`, `H1-UPA-01`)**, **H1 `2 × 1,000 L` Potable Cisterns + `600 L` Surge + `1 bar N₂` Paschen Breakers (`680 kg`, `H1-CST-01`)**, **H1 Central OGA Electrolyzer & TCCS (`540 kg`, `H1-OGA-01`)**, **H2 `120 L/sol` Crop-Transpiration CHX Dehumidifier (`340 kg`, `H2-CHX-01`)**, **Mobile `200 bar` `N₂/Ar` COPV Swap Cradle (`260 kg`, `ISRU-SWP-01`)**, **H1 NOC/SOC SCADA & DTN Server Cluster (`1.4 t`, `H1-SCAD-01`)**, H1 Machine Shop (`3.8 t`), H1 Trauma Medbay (`1.85 t`), `3 ×` Storm Haven kits (`1.35 t`), H1 Dual-Rig Teleops (`520 kg`, `H1-TEL-02`), and H1 ISS Fold-Away Countermeasure Gym (`390 kg`, `H1-GYM-01`).
- **Deep-Space Comms Upgrade (`1,400 kg`):** `0.6 m` Optical Lasercomm Terminal Dome (`620 kg`, `+49, +16`) + `2.5 m` Ka-Band HGA Dish (`780 kg`, `+58, +8`).
- **Block 2 (`H4–H6`) Pre-Staged Construction Kit (`30,290 kg`):** Autonomous Modular EV Skateboard Hauler w/ **`6,000 kg` (`4.07 m³`) Full-Width Mars Skip** (`1.85 t`, `CON-HAUL-01`), Side Roof-Casting Jig & Compact `0.38 g` Folding LSMS Truss Crane (`920 kg`, `CON-ROOF-01`), Lavacrete Binder Batch 3 (`16.0 t`, `CON-BIND-03`), and `3 ×` Block 2 Prefab Titanium Airlocks + Embedded Steel Door Bucks (`11.52 t`, `HAB-B2-AIRL`).
- **H1 Living Interiors, Library & 2-Year Supplies (`17,763 kg`):** Full H1 galley, dining, lounge, teleops HOTAS console, 2 hygiene pods, 4 berths, `72` hardcover books, H1 4-bay bulk storage (`3.45 t`), 2-year Wave 1 food (`4.59 t`), clothing/laundry/medical (`1.45 t`), commissioning spares (`3.2 t`), and improvised ISRU Trailhead Signpost (`0 kg`, `ISRU-SIGN-01`).

### Ship 4 (`2037-06-25 → 2037-12-17` [Sol 1], Crewed Wave 2 — `89,939.9 kg` Earth Cargo, `58` Line Items)
- **Intact Vehicle Parked on ICON Project Olympus Pad `(180.0, 0.40, 300.0)`:** `VEH-SS-04` (`0 kg` cargo count).
- **Hab 2 & Hab 3 Main Commercial Specialists (`9,660 kg`):** 8 Specialists (*Player, Dr. Keiko Takahashi, Dr. Tessa Lindholm, Dr. Kwame Mensah [H2]; Dr. Elena Reyes, Dr. Lukas Weber, Lin Mei-Hua, Owen "Ollie" Halvorsen [H3]*), 175-day fast-transit cabin/consumables (`7.5 t`), `10 ×` Mars EVA suits (`1.2 t`, total outpost = `16` suits).
- **Block 2 (`H4–H6`) Roof Frames, Liners, Structural Decks & Buried Utilidor (`30,820 kg`):** `36 ×` Vaulted Roof Frame Shells + EPDM Gaskets (`3.6 t`, `HAB-B2-ROOF`), `3 ×` Airtight Vapor-Barrier Pressure Liners (`9.6 t`, `HAB-B2-LIN`), Inter-Floor Decks / Stairs / Hatches / Doors / LEDs (`16.47 t`, `HAB-B2-DECK`), **Armored Concrete-Capped Buried North-Street Utilidor Trench (`1.15 t`, `HAB-B2-UTL`)**, plus ISRU-built Lavacrete Shells & Side-Cast Roof Concrete (`0 kg` Earth, `ISRU-HAB-02`).
- **H2 & H3 Living Interiors & Explicit Named Book Manifest (`6,612 kg`):** 2 galleys, 2 dining sets, 2 lounges, 2 teleops consoles, 4 hygiene pods, 8 private berths, plus `184` itemized clothbound hardcover volumes (`128.4 kg`).
- **H2 Player Hydroponics / Agronomy Lab (`1,813 kg`, `22` itemized SKUs):** Cleanroom fitout, Prep Bench, 24" Lab PC, 121 °C Steam Autoclave, Multi-Ion Photometer, EC/pH probe, `4 L` Stock Jugs, basalt rockwool plugs, TIST Seed Vault, and full Build-Mode Locker Stock.
- **H2 Bio/Chem/Petrology Labs & H3 Commercial Specialist Bays (`8,900 kg`):** Keiko's SynBio/DMM lab (`1.15 t`), Tessa's ICP-OES/IC assay lab (`1.25 t`), Kwame's Field Petrology/Core lab (`1.0 t`), **Elena's Human Factors & Psych lab (`950 kg`, `H3-HFS-01`)**, **Lukas's Geophysics/Glaciology/Space-Weather bay (`1.15 t`, `H3-GEO-01`)**, **Mei's High-Temp Basalt Ceramics & Mineral-Wool crucible lab (`1.85 t`, `H3-MAT-01`)**, and **Ollie's EVA Suits/Robotics/SMD Controls bench (`1.55 t`, `H3-EVA-01`)**.
- **H2/H3 Bulk Storage & 26-Month Outpost Sustenance (`31,500 kg`):** H2 & H3 4-bay bulk storage (`2 × 3.45 t`), 12-Crew 880-Day Surface Food (`13.2 t`), clothing + H2/H3 laundry + hygiene/medical (`3.4 t`), 26-month critical spares (`4.5 t`), and flight packaging (`3.5 t`).

### Ship 5 (`2039-10-05 → 2040-05-22` [Sol 864], Planned Wave 3 Resupply — `79,100.0 kg` Reserved, `5` Line Items)
- **Wave 3 Sustenance & Player-Earned TIST Greenhouse (`50,000 kg`):** `28.0 t` Wave 3 food/spares (`FUT-W3-01`) + `22.0 t` TIST Greenhouse expansion (`FUT-TIST-01`).
- **Block 2 (`H4–H6`, 24-Crew) Utility Expansion (`29,100 kg`):** **`2 × 40 kWe` FSP Reactors `FSP-4/5` (`15.5 t`, `FUT-FSP-02` → `200 kWe` installed / `160 kWe` N+1 firm)**, **Block 2 Substation + `250 kWh` BESS + `108 m²` External Thermal Radiators (`8.1 t`, `FUT-B2P-01`)**, and **Block 2 Core ECLSS / UPA / Cisterns + Optional Act II Duckweed Biofilter Kit (`5.5 t`, `FUT-B2E-01`)** — leaving `20.9 t` open for Wave 3 personal interiors & media gear!

---

## 4. Mandatory Agent Governance Workflow

Whenever any agent adds, changes, or proposes **any** physical object in Watney Protocol:
1. **Audit first:** Open [`docs/MANIFEST.csv`](MANIFEST.csv) and check whether the item is already manifested or fits inside an existing ship's mass margin (`Ship 1–4` for pre-Sol-1 / Sol-1 items; `Ship 5` for Wave-3 future unlocks).
2. **Enforce the 100-tonne hard cap:** Never exceed `100,000 kg` of `in_situ_or_earth = Earth` cargo on any single ship, and never invent an extra Starship inside an occupied synodic window (strictly 1 ship per optimal Earth–Mars window!).
3. **Tag provenance & origin honestly:** Set `in_situ_or_earth` to `Earth` (counts against 100 t), `ISRU` (`0 kg` Earth mass, document local regolith/water mass in `notes`), or `Vehicle` (intact spacecraft structure), and tag `provenance` strictly per [`docs/PROVENANCE.md`](PROVENANCE.md) (`measured`, `fitted`, `assumed`, or `placeholder`).
4. **Re-verify CSV math:** Confirm `total_mass_kg == qty * unit_mass_kg`, RFC-4180 quoting, and `SUM(Earth total_mass_kg) <= 100,000 kg` per ship before finishing the pass.
