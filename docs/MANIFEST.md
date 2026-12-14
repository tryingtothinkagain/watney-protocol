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
1. **Total Earth-launched mass across Ships 1–4 is `316,357.1 kg` (`316.36 t`)** — spanning `133` inventoried line items across Ships 1–5 (`125` Earth-launched, `7` ISRU-built, `1` parked Starship vehicle).
2. **Operational & mass sequencing:** Autonomous excavation, FSP-1/2 power, Rodwell ice, and ICON Project Olympus sintered-pad construction (**Ship 1**, `70.6 t`) must occur one synodic cycle *before* landing heavy ISRU propellant production and 3-hab airlocks/decks on that sintered pad (**Ship 2**, `77.9 t`); Sabatier propellant manufacturing and shell completion must occur *before* Hab 1's 4 pioneers arrive with their countermeasure gym, NOC teleops bay, and pre-staged Block 2 construction kit (**Ship 3**, `79.0 t`, matching `CREW_AND_OUTPOST_BIBLE.md` §1 two-wave history); and Hab 2 + Hab 3's 8 main specialists (including the Player) plus Block 2's roof frames/liners/decks arrive on **Sol 1 (`2037-12-17`)** aboard **Ship 4** (`88.9 t`), which remains **parked upright on the ICON Project Olympus Landing Pad at `(180.0, 0.40, 300.0)`**!

| Ship # | Window | Role | Launch (UTC) | Arrival (UTC) | TOF | Trajectory Class | $C_3$ ($\text{km}^2/\text{s}^2$) | $\Delta v_{\text{TMI}}$ (km/s) | $v_{\text{arr},\infty}$ (km/s) | Earth Cargo (kg) | Margin vs 100 t | % Cap |
| :---: | :---: | --- | :---: | :---: | :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Ship 1** | **2031** | Uncrewed Autonomous Site Prep, FSP-1/2 Power, ROSA, Excavator, 3D-Printer & Rodwell | `2031-01-05` | `2031-10-22` | `290 d` | Type II (216°) Min-Energy | `9.76` | `3.66` | `3.69` | **`70,600.0`** | `29,400.0` | **70.6%** |
| **Ship 2** | **2033** | Uncrewed FSP-3, Sabatier ISRU + Cryo Tanks, `SEV-1` Rover & 3-Hab Airlocks/Liners/Decks | `2033-04-13` | `2033-10-24` | `194 d` | Type I (146°) Min-Energy | `8.80` | `3.62` | `3.38` | **`77,854.0`** | `22,146.0` | **77.9%** |
| **Ship 3** | **2035** | **Crewed Wave 1 (H1 — 4 Pioneers):** H1 Full Interior + NOC/Gym, H2/H3 Base MEP/ECLSS, Comms, Block 2 Binder/Airlocks/Crane | `2035-06-24` | `2036-01-09` | `199 d` | Type I (149°) Min-Energy | `10.23` | `3.68` | `2.66` | **`79,013.1`** | `20,986.9` | **79.0%** |
| **Ship 4** | **2037** | **Crewed Wave 2 (H2+H3 — 8 Crew incl. Player, Sol 1):** H2/H3 Interiors, Hydro Lab, Block 2 Roofs/Liners/Decks, 26-mo Supplies *(Parked on Olympus Pad)* | `2037-06-25` | **`2037-12-17`** *(Sol 1)* | `175 d` | Fast Type I (158°) Crew Transit* | `50.73` | `5.33` | `6.15` *(v_entry 7.94)* | **`88,889.9`** | `11,110.1` | **88.9%** |
| **Ship 5** | **2039** | **Planned Wave 3 Resupply (End of Alpha):** Sustenance + Player-Earned TIST Greenhouse Cargo | `2039-10-05` | `2040-05-22` *(Sol 864)* | `230 d` | Type I (Fast Cargo)** | `19.40` | `4.07` | `3.30` | `50,000.0` *(reserved)* | `50,000.0` *(open)* | **50.0%** |

> **\*Orbital Mechanics Note on Ship 4 (`2037-12-17` Sol 1 Anchor):** The minimum-energy 2037 cargo trajectory departs `2037-08-24` and arrives `2038-03-21` (`209 d`, `C3 = 17.36 km²/s²`, `Δv_TMI = 3.99 km/s`). To deliver the 8-person main science crew on our locked Sol 1 arrival date (`2037-12-17 00:00:00 UTC`, `JD 2465409.5`, `mars_clock.gd`) — 26 sols before Northern Vernal Equinox (`L_s = 346.9°`) while minimizing deep-space GCR exposure — Ship 4 executes a classic SpaceX **Fast Type-I Crew Transfer** (`2037-06-25 → 2037-12-17`, `175 d`, `v_entry = 7.94 km/s < 8.0 km/s` ceramic-tile corridor). Carrying an `88.9 t` payload gives Starship V3 comfortable propulsive margin (`>120 t` theoretical Tsiolkovsky capacity at `5.33 km/s` TMI + `0.85 km/s` landing reserve).  
> **\*\*2039/2040 Resupply Window:** Type-I fast cargo arrives `2040-05-22` (`Sol 864`, `230 d`, `Δv_TMI = 4.07 km/s`); an alternate minimum-energy Type-II cargo flight departs `2039-09-25` and arrives `2040-09-09` (`Sol 971`, `350 d`, `Δv_TMI = 3.77 km/s`).

---

## 3. Per-Ship Cargo Summary & Mission Evolution

### Ship 1 (`2031-01-05 → 2031-10-22`, Uncrewed — `70,600.0 kg` Earth Cargo, `21` Line Items)
- **Primary Power & Microgrid (`22,600 kg`):** `2 × 40 kWe` FSP Reactors (`FSP-1`, `FSP-2`), twin `500 V DC` PMAD skids, armored trunk conduit & beacons, `H1` Substation + `250 kWh` Li-ion BESS (`1,475 kg`, BVAD Table 3-16), and `320 m²` ROSA Solar Field (`4 × 80 m²` wings + MPPT skid) for initial autonomous boot-up.
- **Autonomous Construction & Water (`39,950 kg`):** `8.4 t` Autonomous RASSOR Regolith Excavator, `12.5 t` Lavacrete 3D-Printer Gantry & Mixer Silo, `1.85 t` Microwave Sintering / Brick Press, `12.0 t` Earth-imported lavacrete binder/fiber Batch 1, `4.6 t` Ice Rodwell Rig + `600 kg` heat-traced meltwater pipe.
- **Precursor Comms, Bots & Offload (`5,400 kg`):** `6.0 m` Met/Dust/E-Field Mast, precursor UHF/X-band EDL beacons, autonomous bot fleet (*Gopher-2*, *Sweeper-Actual*, rotorcraft scout), offload crane & pallets.
- **Local ISRU Built (`0 kg` Earth mass):** Grades outpost pad, digs FSP pits & piles `3 ×` radiation berms (`~180 t` local basalt each), **3D-prints the `36 m`-radius ICON Project Olympus Sintered-Basalt Landing Pad & blast deflectors (`~950 t` local basalt)** before Ship 2 arrives, excavates all 3 hab basements, and begins printing H1's lavacrete shell.

### Ship 2 (`2033-04-13 → 2033-10-24`, Uncrewed — `77,854.0 kg` Earth Cargo, `20` Line Items)
- **First Landing on the ICON Project Olympus Pad!**
- **Full Power & Sabatier ISRU (`18,350 kg`):** `FSP-3` (`40 kWe`, completing `120 kWe` N+1 power), `2.2 t` Sabatier/SOEC/CO₂-Freezer Skid (`BVAD` Table 4-85), `2 × 2.6 m` Gold-MLI LOX spheres (`3.4 t`), `2.6 × 4.4 m` Silver-MLI LCH₄ tank (`2.8 t`), `N₂/Ar` buffer COPVs (`1.1 t`), and `3.6 kWe` ZBO Cryocooler + Z-93 radiator (`1.1 t`). Produces `~21 t` LOX, `~7 t` LCH₄, buffer gases, and `>100 t` Rodwell water *before* humans launch (`ISRU-PROP-01`, `0 kg` Earth).
- **Surface Mobility (`7,630 kg`):** `6.2 t` Pressurized Mars Rover `SEV-1` + `280 kg` charging bollard + `1.15 t` 4-Wheel Utility Cart & Core-Drill Trailer.
- **3-Hab Structural Core Fitout (`47,374 kg`):** `10.0 t` Lavacrete Binder Batch 2 (finishes H2, H3 & brick tunnels), `3 ×` Prefab Titanium EVA Airlocks (`10.8 t`), `3 ×` Airtight Pressure Liners (`9.6 t`), `3 ×` Structural Inter-Floor Decks (`10.2 t`), `3 ×` Steel Ship's Stairs (`2.16 t`), `7 ×` Pressure Hatches (`1.16 t`), `33 ×` Interior Sliding Doors (`1.82 t`), `12 ×` Hygiene Stall Dividers (`504 kg`), and full 3-hab LED lighting & switchgear (`1.14 t`).

### Ship 3 (`2035-06-24 → 2036-01-09`, Crewed Wave 1 — `79,013.1 kg` Earth Cargo, `33` Line Items)
- **Hab 1 Advance Pioneers (`6,800 kg`):** 4 Crew (*Nadya Koroleva, Dr. Samira Al-Mansoor, Mateo Delgado, Cal MacLeod*), 199-day transit cabin/consumables (`5.6 t`), `6 ×` Mars EVA suits (`720 kg`).
- **3-Hab Core MEP/ECLSS & H1 Specialized Bays (`22,760 kg`):** Under-Stair MEP cores (`3 × 1.45 t`), Core Hab ECLSS (`3 × 2.4 t`), H1 Central RO/Perchlorate Water Core (`1.6 t`), H1 Machine Shop & CNC/Fab (`3.8 t`), H1 Trauma Medbay (`1.85 t`), `3 ×` Storm Haven kits (`1.35 t`), **H1 Basement NOC/SOC Dual-Rig Teleops Suite (`520 kg`, `H1-TEL-02`)**, and **H1 ISS-Inspired Fold-Away Countermeasure Gym (`390 kg`, `H1-GYM-01`: T2 treadmill, CEVIS bike, E4D rack)**.
- **Deep-Space Comms Upgrade (`1,400 kg`):** `0.6 m` Optical Lasercomm Terminal Dome (`620 kg`) + `2.5 m` Ka-Band HGA Dish (`780 kg`) east of H3.
- **Block 2 (`H4–H6`) Pre-Staged Construction Kit (`30,290 kg`):** Autonomous Tracked Regolith Hopper-Hauler (`1.85 t`, `CON-HAUL-01`), Side Roof-Casting Jig & Compact `0.38 g` Truss Jib Crane (`920 kg`, `CON-ROOF-01`), Lavacrete Binder Batch 3 (`16.0 t`, `CON-BIND-03`), and `3 ×` Block 2 Prefab Titanium Airlocks + Embedded Steel Door Bucks (`11.52 t`, `HAB-B2-AIRL`).
- **H1 Living Interiors, Library & 2-Year Supplies (`17,763 kg`):** Full H1 galley (incl. `36.3 kg` microwave, induction cooktop, `185 kg` fridge-freezer), dining, lounge (incl. Mateo's travel guitar), teleops HOTAS console, 2 hygiene pods, 4 berths, `72` hardcover books (all 17 named classics + reference manuals), H1 4-bay bulk storage (`3.45 t`), 2-year Wave 1 food (`4.59 t`), clothing/laundry/medical (`1.45 t`), commissioning spares (`3.2 t`), and improvised ISRU Trailhead Signpost (`0 kg`, `ISRU-SIGN-01`).

### Ship 4 (`2037-06-25 → 2037-12-17` [Sol 1], Crewed Wave 2 — `88,889.9 kg` Earth Cargo, `57` Line Items)
- **Intact Vehicle Parked on ICON Project Olympus Pad `(180.0, 0.40, 300.0)`:** `VEH-SS-04` (`0 kg` cargo count).
- **Hab 2 & Hab 3 Main Crew (`9,660 kg`):** 8 Specialists (*Player, Keiko Takahashi, Tessa Lindholm, Kwame Mensah; Priya Subramanian, Devon Kowalski, Ollie Halvorsen, Lin Mei-Hua*), 175-day fast-transit cabin/consumables (`7.5 t`), `10 ×` Mars EVA suits (`1.2 t`, total outpost = `16` suits).
- **Block 2 (`H4–H6`) Roof Frames, Liners & Structural Decks (`29,670 kg`):** `36 ×` Vaulted Roof Frame Shells + EPDM Gaskets (`3.6 t`, `HAB-B2-ROOF`), `3 ×` Airtight Vapor-Barrier Pressure Liners (`9.6 t`, `HAB-B2-LIN`), Inter-Floor Decks / Stairs / Hatches / Doors / LEDs (`16.47 t`, `HAB-B2-DECK`), plus ISRU-built Lavacrete Shells & Side-Cast Roof Concrete (`0 kg` Earth, `ISRU-HAB-02`).
- **H2 & H3 Living Interiors & Explicit Named Book Manifest (`6,612 kg`):** 2 galleys (`2 ×` microwaves, cooktops, fridge-freezers), 2 dining sets, 2 lounges, 2 teleops consoles, 4 hygiene pods (planar mirrors, vacuum toilets, rainhead showers), 8 private berths, plus **`184` itemized clothbound hardcover volumes** including every named title in `site_builder.gd` (*Meditations*, *Walden*, *Dracula*, *The Prince*, *Robinson Crusoe*, *War of the Worlds*, *Frankenstein*, *The Time Machine*, *A Princess of Mars*, *20,000 Leagues Under the Sea*, *Treasure Island*, *Don Quixote*, *The Odyssey*, *Moby-Dick*, *The Count of Monte Cristo*, *The Iliad*, *Jane Eyre*) & technical reference manuals (`128.4 kg`).
- **H2 Player Hydroponics / Agronomy Lab (`1,813 kg`, `22` itemized SKUs):** Cleanroom fitout, stainless sink, Prep Bench, 24" Lab PC, 121 °C Steam Autoclave (`48 kg`), Benchtop Multi-Ion Photometer + 400 vials (`12.5 kg`), EC/pH probe + buffers, **`4 L` Stock Jugs** (`5 × Part A`, `5 × Part B`, `4 × pH Down 0.4M HNO₃`, `4 × pH Up 0.4M KOH` = `82.9 kg`), `8 ×` 30-pack sterile basalt rockwool plugs, TIST Seed Vault (*Waldmann's Green Lettuce, Red Robin Dwarf Tomato, Norland Seed Potatoes*), plus full Build-Mode Locker Stock (`6 ×` 2-Tier NFT Racks w/ 30 L 18 W Sumps, `4 ×` 1-Tier 14-site Trial Benches w/ 20 L 9 W Eco Sumps & 10 L Carboys, `36 ×` 110 mm NFT Channels, `16 ×` Linear LED Rigs, `8 ×` 4-Head Peristaltic Dosers, `6 ×` Mini-DWC Germination Trays, `6 ×` 20 L & `4 ×` 40 L DWC Buckets, exterior tau/regolith post).
- **H2 Bio Labs A/B/C & H3 Compute/Robotics/SMD/Optics Bays (`9,000 kg`):** Keiko's SynBio/DMM lab (`1.15 t`), Tessa's ICP-OES/IC assay lab (`1.25 t`), Kwame's Bio-ECLSS lab (`1.0 t`), Priya's 3-rack Compute/SCADA/DTN Vault (`2.6 t`), Devon's Robotics bay (`1.2 t`), Ollie's Firmware/SMD lab (`850 kg`), Mei's RF/Optics/PAR bay (`950 kg`).
- **H2/H3 Bulk Storage & 26-Month Outpost Sustenance (`31,500 kg`):** H2 & H3 4-bay bulk storage (`2 × 3.45 t`: 12 CGA gas bottles, ECLSS filters, 6 × 55-gal fluid drums, wear parts, bulk nutrient salt buckets `Ca(NO₃)₂ / KH₂PO₄ / MgSO₄ / Fe-DTPA`, rockwool/coir bales, CTBs), **12-Crew 880-Day Surface Food (`13.2 t`)**, clothing + H2/H3 laundry + hygiene/medical (`3.4 t`), 26-month critical spares (`4.5 t`), and flight packaging (`3.5 t`).

---

## 4. Mandatory Agent Governance Workflow

Whenever any agent adds, changes, or proposes **any** physical object in Watney Protocol:
1. **Audit first:** Open [`docs/MANIFEST.csv`](MANIFEST.csv) and check whether the item is already manifested or fits inside an existing ship's mass margin (`Ship 1–4` for pre-Sol-1 / Sol-1 items; `Ship 5` for Wave-3 future unlocks).
2. **Enforce the 100-tonne hard cap:** Never exceed `100,000 kg` of `in_situ_or_earth = Earth` cargo on any single ship, and never invent an extra Starship inside an occupied synodic window (strictly 1 ship per optimal Earth–Mars window!).
3. **Tag provenance & origin honestly:** Set `in_situ_or_earth` to `Earth` (counts against 100 t), `ISRU` (`0 kg` Earth mass, document local regolith/water mass in `notes`), or `Vehicle` (intact spacecraft structure), and tag `provenance` strictly per [`docs/PROVENANCE.md`](PROVENANCE.md) (`measured`, `fitted`, `assumed`, or `placeholder`).
4. **Re-verify CSV math:** Confirm `total_mass_kg == qty * unit_mass_kg`, RFC-4180 quoting, and `SUM(Earth total_mass_kg) <= 100,000 kg` per ship before finishing the pass.
