# Arcadia Planitia Outpost — Master Cargo & Hardware Manifest (`D-031`)

> **Single Source of Truth:** [`docs/MANIFEST.csv`](MANIFEST.csv)  
> **Governance Status:** **MANDATORY REFERENCE** for all Watney Protocol agents (`docs/AGENT_GUIDE.md` Rule #10, locked under **`D-031`**).  
> **Rule:** **IFF** an agent adds, modifies, or proposes *any* surface or interior hardware/item in the game — from a nuclear reactor, solar carpet, or bulldozer down to a microwave, hardcover book, or jug of plant nutrients — it **MUST** be verified against the per-ship **`100,000 kg` Mars-surface Earth cargo cap** and logged in [`docs/MANIFEST.csv`](MANIFEST.csv) with `ship_no`, real-world JPL synodic `launch_date_utc`, `arrival_date_utc`, mass, and provenance (`docs/PROVENANCE.md`).

---

## 1. SpaceX Starship Mars-Surface Fleet Baseline (`D-031` Option B)

Per Director guidance (`D-031`) and SpaceX Starship V3 technical architecture documentation (2024–2025 Starbase updates):

| Vehicle Parameter | Value | Provenance | Basis / Notes |
| --- | --- | --- | --- |
| **Launch & Landing System** | SpaceX **Starship V3** (Super Heavy + Ship, Raptor 3, LEO orbital propellant refilling) | `measured` | Official SpaceX Mars architecture (`spacex.com`; 2024–2025 Starbase V3 specs, ~124.4 m stacked) |
| **Universal Hull Standard (`D-031`)** | **Identical full-TPS heatshield + 4 aero-flap Starship V3 hulls across ALL Mars ships** | `measured` | Every Starship arriving at Mars (Wave 0 precursors AND Wave 1–3 crewed liners) uses the identical full-TPS 4-flap V3 orbital/EDL flight vehicle — zero bespoke stripped-down one-way hulls! |
| **Mars-Surface Useful Payload Cap (Hard Lock)** | **`100,000 kg` (100 metric tonnes)** Earth cargo per Starship | `measured` | Conservative SpaceX Mars-surface baseline with full LEO orbital refilling (`100 t` hard ceiling per ship; aspirational `150–200 t` stretch claims are not assumed) |
| **Cadence Architecture (`D-031`)** | **Multi-ship waves per optimal Earth–Mars synodic transfer window** (~26 months) | `assumed` | Lifts the legacy 1-ship/window cap: Wave 0 (`2033`, 3 robotic ships), Wave 1 (`2035`, 1 pioneer ship), Wave 2 (`2037`, 1 commercial ship), Wave 3 (`2039/2040`, `SHIP-06` + open multi-ship expansion companions!) |
| **Permanent Propellant Turnaround (`D-031`)** | **`4.60 ha` (`46,000 m²`) ground-rolled IMM3J solar carpet + `3.21 MWe` daytime PEM/Sabatier ISRU** | `fitted` | Synthesizes **`1,200 t/synod`** methalox (`O/F = 3.5:1`) straight into active parked Starships on Twin Olympus Pads 1 & 2, enabling permanent Earth-return cycling! |
| **ISRU & Vehicle Accounting Rule** | Local Martian materials (`in_situ_or_earth = ISRU`) and intact Starship hulls (`Vehicle`) count as **`0 kg`** against the `100,000 kg` Earth cargo cap | `assumed` | Keeps local sintered basalt/lavacrete/propellant and all 5 landed Starship hulls (`VEH-SS-01..05`) transparently inventoried without double-counting against Earth payload |

---

## 2. Real-World Earth–Mars Synodic Transfer Calendar (2033–2040)

Optimal transfer windows were solved directly from JPL J2000 Keplerian planetary states via heliocentric Lambert optimization (`Δv_TMI` computed from 200 km circular LEO; Mars atmospheric entry `v_entry` computed assuming direct aerobraking/EDL).

**Why Option B Multi-Ship Waves (`Wave 0` 3 ships + `Wave 1` 1 ship + `Wave 2` 1 ship → `438.12 t` by Sol 1) is the Physically Truthful Foundation:**
1. **Total Earth-launched cargo across `SHIP-01..05` (delivered before/on Sol 1) is `438,121.5 kg` (`438.12 t`)** — spanning **`157` inventoried line items** across `SHIP-01..06` (`145` Earth-launched, `7` ISRU-built, `5` landed Starship V3 vehicles).
2. **Real-world permanent Starship turnaround from Wave 0:** Launching three robotic ships together in **Wave 0 (`2033`)** delivers `FSP-1/2/3` (`120 kWe` N+1 base power), `4×` glacial ice Rodwells (`1` domestic + `3` pad ISRU), `2×` IPEx excavators, lavacrete 3D-printer/sinterer, all 3 hab shells/radiators/mobility, the **`3.21 MWe` daytime-cycling PEM/Sabatier + CO₂-freezer/liquefier plant (`24.1 t`)**, and the **`4.60 ha` rugged flat ground-rolled IMM3J solar propellant carpet (`69.0 t`)**. All three Wave 0 hulls (`VEH-SS-01..03`) remain parked as permanent dusty precursor hulks in the **NW Precursor LZ (`(-210,+290)`, `(-275,+315)`, `(-340,+295)`)** while robots sinter **Twin ICON Project Olympus Pads 1 `(+180,+300)` & 2 `(+360,+300)`** ahead of crew arrival.
3. **Active Twin-Pad Turnaround on Sol 1 (`2037-12-17`):** **Wave 1 (`SHIP-04`, `2035`)** lands Hab 1's 4 Meridian pioneers on **Olympus Pad 1 `(+180,+300)`** (`689 sols` dusty on Sol 1, actively hooked to the valved Twin-Pad cryo manifold at `~65–70%` fill → hits `1,200 t` by Aug–Oct 2038 for its **`2039-07-23` Earth return**!). **Wave 2 (`SHIP-05`, `2037`)** — **the Player's Ship** — lands 8 commercial/research specialists on **Olympus Pad 2 `(+360,+300)`** (`0 sols` gleaming stainless, crew elevator lowered to the pad), queued next on the cryo manifold!

| Wave | Ship ID | Window | Role & Parked Surface Location | Launch (UTC) | Arrival (UTC) | TOF | Trajectory Class | $C_3$ ($\text{km}^2/\text{s}^2$) | $\Delta v_{\text{TMI}}$ (km/s) | $v_{\text{arr},\infty}$ (km/s) | Earth Cargo (kg) | Margin vs 100 t | % Cap |
| :---: | :---: | :---: | --- | :---: | :---: | :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Wave 0** | **SHIP-01** | **2033** | Uncrewed Power/Water/Civil (`FSP-1/2/3`, ROSA, `4×` Rodwells, `2×` IPEx, 3D-Printer/Sinterer) · *NW Precursor LZ `(-210,+290)`* | `2033-04-13` | `2033-10-24` | `194 d` | Type I (146°) Min-Energy | `8.80` | `3.62` | `3.38` | **`87,050.0`** | `12,950.0` | **87.1%** |
| **Wave 0** | **SHIP-02** | **2033** | Uncrewed Hab Shells, Mobility (`SEV-1`/Tractor), Radiators & **`3.21 MWe` PEM/Sabatier + Twin-Pad Cryo ISRU (`24.1 t`)** · *NW Precursor LZ `(-275,+315)`* | `2033-04-13` | `2033-10-24` | `194 d` | Type I (146°) Min-Energy | `8.80` | `3.62` | `3.38` | **`90,000.0`** | `10,000.0` | **90.0%** |
| **Wave 0** | **SHIP-03** | **2033** | Uncrewed **`4.60 ha` Ground-Rolled Solar Propellant Carpet (`69 t`)**, Unroller Sled, Busbars/MPPT & Twin-Pad Prep · *NW Precursor LZ `(-340,+295)`* | `2033-04-13` | `2033-10-24` | `194 d` | Type I (146°) Min-Energy | `8.80` | `3.62` | `3.38` | **`85,500.0`** | `14,500.0` | **85.5%** |
| **Wave 1** | **SHIP-04** | **2035** | **Crewed Pioneers (H1 — 4 Meridian Staff):** H1 Full Interior + `B-01` NOC + `B-03+B-04` Full Shop, UPS/IFHX, UPA/OGA, Comms, Block 2 Kit · ***Active Pad 1 `(+180,+300)`*** | `2035-06-24` | `2036-01-09` | `199 d` | Type I (149°) Min-Energy | `10.23` | `3.68` | `2.66` | **`85,251.5`** | `14,748.5` | **85.3%** |
| **Wave 2** | **SHIP-05** | **2037** | **Crewed Commercial Cohort (H2+H3 — 8 Specialists incl. PLAYER, Sol 1):** H2/H3 Labs + Safety Utilities, Hydro Lab, Block 2 Roofs/Utilidor · ***Active Pad 2 `(+360,+300)`*** | `2037-06-25` | **`2037-12-17`** *(Sol 1)* | `175 d` | Fast Type I (158°) Crew Transit* | `50.73` | `5.33` | `6.15` *(v_entry 7.94)* | **`90,320.0`** | `9,680.0` | **90.3%** |
| **Wave 3** | **SHIP-06** | **2039** | **Planned Wave 3 Expansion Fleet Anchor (End of Alpha):** Sustenance, TIST Greenhouse, `FSP-4/5` (`200 kWe`), Block 2 Sub/Radiators/ECLSS *(+ open companion ships!)* | `2039-10-05` | `2040-05-22` *(Sol 864)* | `230 d` | Type I (Fast Cargo)** | `19.40` | `4.07` | `3.30` | `79,100.0` *(reserved)* | `20,900.0` *(open)* | **79.1%** |

> **\*Orbital Mechanics Note on `SHIP-05` (`2037-12-17` Sol 1 Anchor):** The minimum-energy 2037 cargo trajectory departs `2037-08-24` and arrives `2038-03-21` (`209 d`, `C3 = 17.36 km²/s²`, `Δv_TMI = 3.99 km/s`). To deliver the 8-person main science crew on our locked Sol 1 arrival date (`2037-12-17 00:00:00 UTC`, `JD 2465409.5`, `mars_clock.gd`) — 26 sols before Northern Vernal Equinox (`L_s = 346.9°`) while minimizing deep-space GCR exposure — `SHIP-05` executes a classic SpaceX **Fast Type-I Crew Transfer** (`2037-06-25 → 2037-12-17`, `175 d`, `v_entry = 7.94 km/s < 8.0 km/s` ceramic-tile corridor). Carrying `90.3 t` gives Starship V3 comfortable propulsive margin (`>120 t` theoretical Tsiolkovsky capacity at `5.33 km/s` TMI + `0.85 km/s` landing reserve).  
> **\*\*Wave 3 (`2039/2040`) & `SHIP-04` Return (`2039-07-23`):** `SHIP-04` departs Pad 1 on **`2039-07-23`** with `1,200 t` of locally synthesized methalox before Wave 3's `SHIP-06` (and any Act II/III Wave 3 companion ships!) arrives on `2040-05-22` (`Sol 864`, `230 d`, `Δv_TMI = 4.07 km/s`).

---

## 3. Per-Ship Cargo Summary & Mission Evolution

### Wave 0 (`2033-04-13 → 2033-10-24`, Uncrewed Robotic Site-Prep Fleet — 3 Permanent Dusty Precursor Hulks in NW Precursor LZ)

#### `SHIP-01` — Power, Water & Civil Engineering (`87,050.0 kg` Earth Cargo, `23` Line Items · Hulk `VEH-SS-01` at `(-210, +290)`)
- **Complete Base Nuclear & Solar Power (`33,000 kg`):** All **`3 × 40 kWe` FSP Reactors (`FSP-1, FSP-2, FSP-3` = `21.6 t`)** + `3 × 500 V DC` PMAD skids (`1.65 t`), completing `120 kWe` N+1 base power on Wave 0; armored dual-trunk conduit & beacons (`1.75 t`); `H1` Substation (`2.725 t`) + `250 kWh` Li-ion BESS (`1.475 t`, BVAD Table 3-16); and `320 m²` ROSA Solar Field + MPPT skid (`3.8 t`) for autonomous boot-up.
- **Autonomous Construction Fleet (`32,050 kg`):** **`2 × 2.85 t` (`5.7 t`) Redundant Matched Pair of NASA KSC IPEx/RASSOR Dual-End Spiral-Volute Excavators (`CON-EXC-01`, `D-027`)**, `12.5 t` Rail-Less 4-Pod Titanium Crawler Lavacrete 3D-Printer Gantry (`CON-PRT-01`, `D-029`), `1.85 t` Swappable 2.45 GHz Microwave Sinterer / Brick Press (`CON-SINT-01`), and `12.0 t` Earth-imported lavacrete binder/fiber Batch 1.
- **4× Glacial Ice Rodwells (`16,600 kg`):** `1 ×` Domestic Rodwell Rig (`4.6 t`, `(-72, +8)`) + `31 m` heat-traced meltwater pipe (`600 kg`) PLUS **`3 × 3.8 t` (`11.4 t`) Pad-Side High-Output ISRU Glacial Ice Rodwells (`WTR-ROD-02/03/04`)** supplying `~2,000+ L/sol` water directly to the `3.21 MWe` propellant plant!
- **Precursor Comms, Bots & Offload (`5,400 kg`):** `6.0 m` Met/Dust/E-Field Mast, Twin-Pad UHF/X-band EDL beacons, autonomous bot fleet (*Gopher-2*, *Sweeper-Actual*, rotorcraft scout), and robotic offload crane/pallets (`4.2 t`).
- **Local ISRU Built (`0 kg` Earth mass):** Grades outpost pad, digs FSP pits & berms, **sinters Twin ICON Project Olympus Landing Pads 1 `(+180,+300)` & 2 `(+360,+300)` + 3D-printed blast baffles (`~1,900 t` local basalt)** before Wave 1 arrives, excavates Block 1 basements, and prints `H1–H3` lavacrete shells & brick tunnels.

#### `SHIP-02` — Hab Shells, Mobility & `3.21 MWe` Core ISRU (`90,000.0 kg` Earth Cargo, `24` Line Items · Hulk `VEH-SS-02` at `(-275, +315)`)
- **Permanent Turnaround `3.21 MWe` Pad-Side ISRU Propellant Farm (`24,100 kg` total):** **`3.21 MWe` Daytime-Cycling PEM Water Electrolyzer, Sabatier Reactor & CO₂ Cryo-Freezer/Liquefier Plant (`12.2 t`, `ISRU-SAB-01`)**, `2 × 2.6 m` Gold-MLI LOX surge spheres (`3.4 t`), `2.6 × 4.4 m` Silver-MLI LCH₄ surge tank (`2.8 t`), `N₂/Ar` buffer COPVs (`1.1 t`), **Daytime-Subcooling ZBO Cryocooler Skid (`1.8 t`, `ISRU-ZBO-01`)**, and **`26 m²` Z-93 Process Radiator + Valved Twin-Pad Vacuum-Jacketed Cryo Manifold (`Pad 1` & `Pad 2`) + HVDC Depot Feeder (`2.8 t`, `ISRU-DEP-01`)** shielded by a `3.0 m` East blast berm (`281 m` from `H6` — full 20%-TNT NASA IBD!).
- **Block 1 External Thermal, Hazmat & Tunnel Utility Backbone (`5,270 kg`):** `109 m²` South-Corridor Silver-Teflon External Habitat Thermal Radiator Arrays (`3.9 t`, `HAB-RAD-01`), Exterior Perchlorate RO Brine Evaporator & 4× Sealed Salt-Cake Drums (`420 kg`, `WTR-BRN-01`), and Block 1 Pressurized Brick-Tunnel Utility Chases (`950 kg`, `HAB-TUN-01`).
- **Surface Mobility (`7,630 kg`):** `6.2 t` Pressurized Mars Rover `SEV-1` (`-17.5, +16.0`) + `280 kg` charging bollard + `1.15 t` 4-Wheel Modular EV Utility Tractor & Core-Drill/COPV Trailer (`+15.5, +16.0`, `D-029`).
- **3-Hab Structural Core Fitout & Rigging (`53,000 kg`):** `10.0 t` Lavacrete Binder Batch 2, `3 ×` Prefab Titanium EVA Airlocks (`10.8 t`), `3 ×` Airtight Pressure Liners (`9.6 t`), `3 ×` Inter-Floor Decks (`10.2 t`), `3 ×` Ship's Stairs (`2.16 t`), `7 ×` Pressure Hatches (`1.16 t`), `33 ×` Interior Sliding Doors (`1.82 t`), `12 ×` Hygiene Stall Dividers (`504 kg`), 3-hab LED lighting (`1.14 t`), and heavy ISRU skid frames/pallets/rigging (`5,626 kg`, `CON-PACK-02`).

#### `SHIP-03` — `4.60 ha` Solar Propellant Carpet & Twin-Pad Prep (`85,500.0 kg` Earth Cargo, `4` Line Items · Hulk `VEH-SS-03` at `(-340, +295)`)
- **`4.60 ha` (`46,000 m²`) Rugged Ground-Rolled IMM3J Solar Propellant Carpet (`69,000 kg`, `PWR-SOL-01`):** `230 × 200 m²` modular `1.50 kg/m²` flat solar blanket rolls deployed across the **North Relocatable Solar-ISRU Field (`+100..+320, +370..+580`)** — delivering `3.21 MWe` daytime power for permanent `1,200 t/synod` Starship methalox synthesis while staying 100% modular/relocatable out of the East/North hab expansion corridor!
- **Autonomous Unroller Sled, HVDC Busbars & Twin-Pad Civil Prep (`16,500 kg`):** Robotic solar-blanket unroller sled, aluminum HVDC busbars, combiner boxes, MPPT inverters & ground anchors (`9.5 t`, `PWR-SOL-02`) + Twin Olympus Pad 1 & 2 sintering/civil prep kit, blast baffle forms, beacons & offload rigging (`7.0 t`, `CON-PAD-01`).

---

### Wave 1 (`2035-06-24 → 2036-01-09`, Crewed Pioneer Ship — `SHIP-04`: `85,251.5 kg`, `41` Line Items)
- **Active Vehicle on Olympus Pad 1 `(+180, +300)`:** `VEH-SS-04` (`0 kg` cargo count) — moderately dusty (`689 sols` on Sol 1), hooked to the Sabatier cryo line on priority refill (`~65–70%` full on Sol 1 → `1,200 t` by Aug–Oct 2038 for **`2039-07-23` Earth return**!).
- **Hab 1 Advance Pioneers (`6,800 kg`):** 4 Meridian Foundation Staff (*Nadya Koroleva, Dr. Samira Al-Mansoor, Mateo Delgado, Cal MacLeod*), 199-day transit cabin/consumables (`5.6 t`), `6 ×` Mars EVA suits (`720 kg`).
- **3-Hab Core MEP/ECLSS, Interior Safety Utilities & Swapped H1 Bays (`27,865 kg`):** Under-Stair MEP cores (`3 × 1.45 t`), Core Hab ECLSS (`3 × 2.4 t`), `3×` Per-Hab `20 kWh` LFP Emergency UPS + `15 kWth` Glycol `IFHX`/tunnel valves (`600 kg`, `HAB-UPS-01`, `D-030`), H1 Specialized Bay Utilities (`465 kg`, `H1-HVAC-01`), H1 Central RO/Perchlorate Core (`1.6 t`), UPA/BPA/HMC (`920 kg`), `2 × 1,000 L` Potable Cisterns + `600 L` Surge + Paschen Breakers (`680 kg`), OGA/TCCS (`540 kg`), H2 `120 L/sol` CHX Dehumidifier (`340 kg`), Mobile `200 bar` `N₂/Ar` COPV Cradle (`260 kg`), **`H1 B-01` Compact NOC/SOC (`H1-TEL-02` `520 kg` + `H1-SCAD-01` `1.4 t`, `D-030`)**, **`H1 B-03+B-04` Full Machine & Nozzle Shop (`5.4 t`, `H1-FAB-01`, `D-030`)**, Trauma Medbay (`1.85 t`), `3 ×` Storm Havens (`1.35 t`), and H1 ISS Fold-Away Countermeasure Gym (`390 kg`).
- **Deep-Space Comms Upgrade (`1,400 kg`):** `0.6 m` Optical Lasercomm Terminal Dome (`620 kg`) + `2.5 m` Ka-Band HGA Dish (`780 kg`).
- **Block 2 (`H4–H6`) Pre-Staged Construction Kit (`30,290 kg`):** Autonomous EV Skateboard Hauler w/ `6,000 kg` Full-Width Skip (`1.85 t`, `CON-HAUL-01`), Side Roof-Casting Jig & Folding LSMS Truss Crane (`920 kg`, `CON-ROOF-01`), Lavacrete Binder Batch 3 (`16.0 t`), and `3 ×` Block 2 Prefab Titanium Airlocks + Embedded Steel Door Bucks (`11.52 t`).
- **H1 Living Interiors, Curated Library & 2-Year Supplies (`18,896 kg`):** Full H1 galley, dining, lounge *(upstairs `H1-TEL-01` removed per `D-030`)*, 2 hygiene pods, 4 trimmed berths (`290 kg/berth`), `28` curated books (`20.2 kg`), H1 4-bay bulk storage (`3.45 t`), 2-year Wave 1 food (`4.59 t`), clothing/laundry/medical (`1.45 t`), commissioning spares (`3.2 t`), flight packaging (`3.2 t`), and improvised ISRU Trailhead Signpost (`0 kg`).

---

### Wave 2 (`2037-06-25 → 2037-12-17` [Sol 1], Crewed Commercial Cohort — `SHIP-05` [PLAYER'S SHIP]: `90,320.0 kg`, `60` Line Items)
- **Active Vehicle on Olympus Pad 2 `(+360, +300)`:** `VEH-SS-05` (`0 kg` cargo count) — gleaming `0-sol` stainless Starship V3 with crew elevator lowered to the sintered pad; queued next on the Twin-Pad cryo manifold once `SHIP-04` departs.
- **Hab 2 & Hab 3 Main Commercial Specialists (`9,660 kg`):** 8 Specialists (*Player, Dr. Keiko Takahashi, Dr. Tessa Lindholm, Dr. Kwame Mensah [H2]; Dr. Elena Reyes, Dr. Lukas Weber, Lin Mei-Hua, Owen "Ollie" Halvorsen [H3]*), 175-day fast-transit cabin/consumables (`7.5 t`), `10 ×` Mars EVA suits (`1.2 t`, total outpost = `16` suits).
- **Block 2 (`H4–H6`) Roof Frames, Liners, Structural Decks & Buried Utilidor (`30,820 kg`):** `36 ×` Vaulted Roof Frame Shells + EPDM Gaskets (`3.6 t`), `3 ×` Vapor-Barrier Pressure Liners (`9.6 t`), Inter-Floor Decks / Stairs / Hatches / Doors / LEDs (`16.47 t`), Armored Concrete-Capped North-Street Utilidor (`1.15 t`), plus ISRU-built Block 2 Lavacrete Shells & Side-Cast Concrete (`0 kg` Earth).
- **H2 & H3 Living Interiors & Curated Library (`6,462 kg`):** 2 galleys, 2 dining sets, 2 lounges, 2 teleops consoles, 4 hygiene pods, 8 trimmed private berths (`290 kg/berth`), plus `72` curated hardcover volumes (`55.2 kg` — total outpost physical books = `100` vols / `75.4 kg`).
- **H2 Player Hydroponics / Agronomy Lab (`1,878 kg`, `22` itemized SKUs):** Cleanroom fitout, Prep Bench, 24" Lab PC, 121 °C Steam Autoclave, Multi-Ion Photometer, EC/pH probe, `4 L` Stock Jugs, basalt rockwool plugs, TIST Seed Vault, and full Build-Mode Locker Stock.
- **H2 Bio/Chem/Petrology Labs, H3 Commercial Bays & Specialized Lab Safety Utilities (`10,000 kg`):** Keiko (`1.15 t`), Tessa (`1.25 t`), Kwame (`1.0 t`), Elena (`950 kg`), Lukas (`1.15 t`), Mei (`1.85 t`), Ollie (`1.55 t`), plus `H3-UTL-01` (`640 kg`: Mei `12 kWth` direct-glycol kiln jacket/hood, Ollie vented Li-ion fire vault/`300 bar` xEMU manifold, Lukas glovebox/`-30 °C` chest, Elena acoustic AHU, RF coldplate) and `H2-UTL-01` (`460 kg`: Keiko biosafety hood/`-80 °C` freezer, Tessa acid scrubber/`Ar` ICP line, Kwame wet rock-saw catch & H2 dimmable grow-light bus).
- **H2/H3 Bulk Storage & 26-Month Outpost Sustenance (`31,500 kg`):** H2 & H3 4-bay bulk storage (`2 × 3.45 t`), 12-Crew 880-Day Surface Food (`13.2 t`), clothing + H2/H3 laundry + hygiene/medical (`3.4 t`), 26-month critical spares (`4.5 t`), and flight packaging (`3.5 t`).

---

### Wave 3 (`2039-10-05 → 2040-05-22` [Sol 864], Planned Expansion Fleet — `SHIP-06`: `79,100.0 kg` Reserved, `5` Line Items)
- **Wave 3 Sustenance & Player-Earned TIST Greenhouse (`50,000 kg`):** `28.0 t` Wave 3 food/spares (`FUT-W3-01`) + `22.0 t` TIST Greenhouse expansion (`FUT-TIST-01`).
- **Block 2 (`H4–H6`, 24-Crew) Utility Expansion (`29,100 kg`):** `2 × 40 kWe` FSP Reactors `FSP-4/5` (`15.5 t` → `200 kWe` installed / `160 kWe` N+1 firm), Block 2 Substation + `250 kWh` BESS + `108 m²` External Radiators (`8.1 t`), and Block 2 Core ECLSS / UPA / Cisterns + Optional Act II Duckweed Biofilter Kit (`5.5 t`) — leaving `20.9 t` open on `SHIP-06` plus **multi-ship Wave 3 expansion companions open for Act II/III**!

---

## 4. Mandatory Agent Governance Workflow

Whenever any agent adds, changes, or proposes **any** physical object in Watney Protocol:
1. **Audit first:** Open [`docs/MANIFEST.csv`](MANIFEST.csv) and check whether the item is already manifested or fits inside an existing ship's mass margin (`SHIP-01..05` for pre-Sol-1 / Sol-1 items; `SHIP-06+` for Wave-3 future unlocks).
2. **Enforce the 100-tonne per-ship hard cap & universal hull rule (`D-031`):** Never exceed `100,000 kg` of `in_situ_or_earth = Earth` cargo on any single Starship. Multi-ship waves are permitted per optimal JPL synodic transfer window, and **every Mars Starship MUST use the identical full-TPS heatshield + 4 aero-flap V3 hull**.
3. **Tag provenance & origin honestly:** Set `in_situ_or_earth` to `Earth` (counts against 100 t), `ISRU` (`0 kg` Earth mass, document local regolith/water/propellant mass in `notes`), or `Vehicle` (intact Starship V3 structure), and tag `provenance` strictly per [`docs/PROVENANCE.md`](PROVENANCE.md) (`measured`, `fitted`, `assumed`, or `placeholder`).
4. **Re-verify CSV math:** Confirm `total_mass_kg == qty * unit_mass_kg`, RFC-4180 quoting, and `SUM(Earth total_mass_kg) <= 100,000 kg` per ship before finishing the pass.
