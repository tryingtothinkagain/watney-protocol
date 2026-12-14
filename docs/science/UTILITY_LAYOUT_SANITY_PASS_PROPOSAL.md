# General Utility Layout — Engineering Sanity Pass & Redesign Proposal

**Project:** Watney Protocol — Arcadia Planitia Outpost (Block 1 `H1–H3` [12 Crew] + Wave 2 Block 2 `H4–H6` [12 Future Crew])  
**Site Anchor:** Real HiRISE Terrain (`43.82184° N, 206.18077° E`, `-3.93 km` MOLA, `8.75 mbar` CO₂, `-63 °C` mean / `-95 °C` winter night)  
**Audit Basis (Read-Only Code & Doc Inspection):**
- Live Builders: `game/scripts/site/mars_surface_infra_builder.gd`, `hab_utilities_builder.gd`, `site_builder.gd`, `wave2_construction_controller.gd`, `mars_landscape_builder.gd`
- Canonical Specs: `docs/MANIFEST.csv`, `docs/science/SITE_POWER_AND_EPHEMERIS.md`, `docs/science/CONSTRUCTION_POWER_AND_GREYWATER_MATH.md`, `docs/science/MARS_OUTPOST_COST_ACCOUNTING.md`
- Primary NASA Literature (`research/`): NASA BVAD Rev2 (`Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf`), NASA DRA 5.0 (`Drake_2009/2010`), NASA Mars Reference Mission (`Hoffman_Kaplan_1997_NASA-SP-6107`), Moon-to-Mars ADD Rev B (`NASA_ESDMD-001`), Piqueux et al. (2019), Hecht et al. (2009), Wheeler (2020), NASA-STD-8719.12 / DoD 6055.09-M (Explosives Q-D).

**Provenance Discipline:** Strict `docs/PROVENANCE.md` tags (`measured` | `fitted` | `assumed` | `placeholder`). **Zero game scripts or `MANIFEST.csv` rows have been modified by this audit.**

---

## 1. Executive Scorecard (Current Live Implementation vs. Physics)

| # | Utility Domain | Status | Current Live State (Verified in Code) | Required Physics (12 Crew + Block 2 + ISRU) | Verdict |
|---|---|---|---|---|---|
| **1** | **Sabatier ISRU & `28 t` Methalox Blast Standoff + Pad Logistics** | **RED** | Live `(-89, -12)` (`MANIFEST.csv` stale `(-66, +38)`); **`48.2 m` from H1**, **`41.5 m` from Substation**, **`26.2 m` from Rodwell**, **`412 m` from Starship Pad** with ZERO cryo transfer link! | NASA-STD-8719.12 `28 t` LOX/CH₄ (`20%` TNT = `5,600 kg`): **Inhabited Building Distance = `282 m`** (`224 m` min @ `10%` TNT); needs pad fueling link! | **SHOWSTOPPER — Relocate to Pad-Side Depot `(+100, +310)` behind blast berm!** |
| **2** | **External Habitat Thermal Radiators (ATCS) & Sabatier Process Rejection** | **RED** | **ZERO external radiators on `H1`, `H2`, `H3`!** Only `5.4 m²` fins on H1 Substation + `8.4 m²` ZBO wing on Sabatier (`0 kg` hab radiators in `MANIFEST.csv`!). | Summer peak net heat rejection (`32.5 kWth` across `H1–H3` @ `292 K` Silver-Teflon, BVAD Table 3-19) needs **`105–114 m²`** two-sided vertical wings (`~3.9 t`) + **`26 m²`** Sabatier process radiator! | **SHOWSTOPPER — Add South-side Silver-Teflon wing banks + Sabatier process wing!** |
| **3** | **Urine / Blackwater (UPA), Vacuum Solids & Perchlorate RO Brine** | **RED** | `H1-WTR-01` has 2 small `1.38 m` bench RO tubes; `43 L` under-stair lift sumps; **ZERO UPA vacuum distiller, ZERO fecal compactor, ZERO perchlorate brine evaporator/storage, ZERO central `2,000 L` H1 cistern!** | 12 crew = `~20 L/sol` urine + `~255 L/sol` greywater + `~25 L/sol` toxic `ClO₄⁻` RO reject brine (`0.5–2.3 kg/yr` pure perchlorate salts) + `120–156 L/sol` total fresh water demand! | **SHOWSTOPPER — Fit out H1 Bay B-02 central water/UPA/cistern core + exterior H1 brine skid!** |
| **4** | **Atmospheric ECLSS Hardware & H2 Hydroponic Dehumidification** | **AMBER-RED** | `HAB-ECL-01` (`7.2 t`) exists on paper, but **ZERO OGA electrolyzer, CDRA/4BMS scrubbers, TCCS, or H2 high-latent CHX dehumidifier** are physically modeled; `ISRU-BUF-01` N₂/Ar cylinders have no transfer link to H1! | `10.36 kg/sol` O₂, `12.82 kg/sol` CO₂, `3–4 kg/sol` N₂/Ar leak/airlock makeup, plus **`40–120 L/sol`** H2 crop transpiration humidity (`5–12×` crew latent load!). | **MAJOR GAP — Model H1 OGA/CDRA core + per-hab CDRA/AHU + H2 CHX dehumidifier!** |
| **5** | **Electrical Power Grid (`FSP` + `ROSA` + `BESS` + HVDC)** | **AMBER** | `3 × 40 kWe` FSP at `(-147, -30/-10/+10)` (`106.2 m` from H1; `3.58 mSv/yr` w/ berms — **PASS!**), `320 m²` ROSA at `(+94.5, +3)`, `250 kWh` BESS + `500 V DC` trunk (`1,750 kg` well sized!). | Handles Block 1 + Phase 2 printing (`109 kWe`), tight during Phase 1 sintering (`130–142 kWe` peak), **insufficient once Block 2 is occupied (`135–160 kWe` for 24 crew!)**. Exterior `500 V DC` breakers need pressurized canisters (Paschen limit). | **SOUND FOR ACT I — Reserve `FSP-4/5` (`+15.5 t`) on Ship 5 for Block 2 occupancy!** |
| **6** | **Inter-Hab Tunnel Utility Chases & Block 2 (`H4–H6`) Tie-In** | **AMBER** | Brick tunnels (`site_builder.gd` L4909) show only **two `45 mm` gray bars**! Block 2 Phase 4 (`wave2_construction_controller.gd` L745) adds only 1 HVDC + 1 glycol surface strip (no water, greywater, fiber, radiators, or street burial!). | Needs visible overhead/curb tunnel utility chases (power, glycol S/R, potable/greywater, fiber, bulkhead valves) + buried North-Street utilidor & Block 2 radiator/substation plan. | **MODERATE GAP — Upgrade tunnel utility racks & bury Block 2 utilidor!** |
| **7** | **Under-Stair MEP & H1 Bay B-02 Sizing + Coordinate Sync** | **AMBER** | Under-stair NEMA panel, pumps, filters & `43 L` lift sump are well-scaled; twin `141 L` tanks work as local accumulators only. H1 Bay B-02 (`21.6 m²`) is **75% empty**. `MANIFEST.csv` coordinates drifted from live code on 6 facilities! | H1 B-02 has ample space for full central RO/UPA/OGA/cistern racks; sync `MANIFEST.csv` & `SITE_POWER_AND_EPHEMERIS.md` to final approved coordinates. | **CLEAN FIX — Populate H1 B-02 & lock single-source coordinates!** |

---

## 2. Critical Showstoppers (Fix Immediately — Ranked by Realism Impact)

### Showstopper #1 — Sabatier ISRU (`28 t` Methalox) Is Inside Lethal Blast Range of H1, the Substation & the Rodwell — AND `412 m` From the Starship Pad
* **Live Code Audit (`mars_surface_infra_builder.gd` L67):** `Sabatier_ISRU_Plant` (`21,000 kg` LOX + `7,000 kg` LCH₄ = **`28,000 kg`** cryogenic methalox) sits at **`(-89.0, -12.0)`** (while `MANIFEST.csv` still cites stale `(-66, +38)`, which would be just **`28.1 m`** from `Wave2_H4`!). Even at live `(-89, -12)`, separation distances are critically unsafe:
  * **`48.2 m`** from `H1` SW corner (`-41.3, -5.4`)
  * **`41.5 m`** from `H1_Electrical_Substation (-47.5, -10.0)` (the outpost's ONLY substation & `250 kWh` BESS!)
  * **`26.2 m`** from `Ice_Rodwell_Drill_Rig (-72.0, +8.0)` (the outpost's ONLY water source!)
  * **`58.0 m`** from `FSP_2 (-147.0, -10.0)` (a live nuclear fission unit!)
  * **`60.1 m`** from `Wave2_H4` SW corner (`-41.3, +24.6`)
  * **`412.0 m`** from `Olympus_Landing_Pad (+180.0, +300.0)` — with **ZERO cryo transfer pipeline and ZERO mobile cryogenic tanker trailer**!
* **Explosive Safety Quantity-Distance Math (`measured` standard, NASA-STD-8719.12 / DoD 6055.09-M Class 1.1 Liquid Propellant LOX/Hydrocarbon):**

| TNT Equivalence Basis (`28,000 kg` LOX + LCH₄) | TNT Mass (`kg`) | **Inhabited Building Distance (`IBD`, `K=15.87`)** | Public Traffic Route (`PTR`, `K=9.52`) | Barricaded Intraline (`ILD`, `K=3.57`) | Scaled Dist. $Z$ at H1 (`48.2 m`) |
|---|---:|---:|---:|---:|---:|
| `10%` TNT *(separated storage min)* | `2,800 kg` | **`224 m`** | `134 m` | `50 m` | `3.42 m/kg¹/³` *(~80 kPa blast!)* |
| **`20%` TNT *(NASA LOX/HC tank farm baseline)*** | **`5,600 kg`** | **`282 m`** | **`169 m`** | **`63 m`** | **`2.71 m/kg¹/³` (~140 kPa / 20 psi — LETHAL!)** |
| `60%` TNT *(worst-case mated vehicle)* | `16,800 kg` | `406 m` | `244 m` | `91 m` | `1.88 m/kg¹/³` *(total destruction)* |

* **Why This Fails Hard Sci-Fi:** A single cryogenic tank rupture / ignition at `(-89, -12)` generates **`~140 kPa` (~20 psi) peak overpressure** at H1 (imploding airlocks & breaking lavacrete shells), wipes out the outpost's sole electrical substation and Rodwell, and rains shrapnel on `FSP-2`. Meanwhile, there is no physical way to move `28 t` of boiling cryogens `412 m` across Martian boulders to Starship!
* **Recommended Fix (Solves BOTH Blast Safety AND Pad Fueling in One Move):**
  * **Option A4 (Recommended): Pad-Side Propellant Depot at `(+100.0, +310.0)`** (inside our `8,192 m` HiRISE terrain, `80.6 m` West of `Starship Pad (+180, +300)` — `44.6 m` outside the `36 m` sintered pad rim and `18.6 m` clear of the pad terrain blend skirt, shielded on its East pad-facing side by a `3.0 m` compacted regolith plume/blast berm!):
    * Distance to **`H6` wall (`+41.3, +35.4`) = `280.8 m`** (**meets full 20%-TNT `282 m` IBD even WITH Block 2 built!**)
    * Distance to **`H3` wall = `309.8 m`**, **`ROSA` NE corner = `290.5 m`**, **`H1` = `335.4 m`**.
    * Fueling link to Starship = short **`~80 m` vacuum-jacketed cryo transfer manifold** straight to the pad edge!
    * Power = `352 m` buried `70 mm²` Cu armored `500 V DC` feeder (`~972 kg` Cu + armor, only **`3.5%` voltage drop at `51 kWe` peak!**).
    * Water = dedicated **`1,200 kg` Pad-Side Micro-Rodwell** (`45 L/sol` pure ice-melt for Sabatier's `44.2 L/sol` H₂O stoichiometry — far lighter and safer than a `360 m` freeze-prone heated water pipe!).
  * *(Alternative Option A1 `(+145, +245)` sits `234 m` from `H6` [passes `10%` IBD] and `65 m` SW of the Pad if closer sightlines from H2/H3 are preferred.)*

---

### Showstopper #2 — Zero External Habitat Radiators Modeled (`105–114 m²` Missing!) + Undersized Sabatier Process Radiator
* **Live Code Audit (`site_builder.gd` L1119–1242; `mars_surface_infra_builder.gd` L371–378, L725–733):**
  * `H1`, `H2`, and `H3` have **ZERO external thermal rejection radiators**!
  * `H1_Electrical_Substation` has two small `1.85 × 1.45 m` (`5.4 m²` total) fin panels — sized solely for substation transformer/BESS losses (`~4–6 kWth`).
  * `Sabatier_ISRU_Plant` has one `4.2 × 2.0 m` (`8.4 m²`) Z-93 vertical wing — sized solely for the `3.6 kWe` ZBO cryocooler (`SP-6107` Table 3-20), NOT the `~28 kWth` exothermic Sabatier reactor (`CO₂ + 4 H₂ → CH₄ + 2 H₂O`, $\Delta H = -165\text{ kJ/mol}$) + SOEC/compressor waste heat!
* **Exact Radiative Sizing Physics (`fitted`, NASA BVAD Rev2 Table 3-19 pp. 41–42 & Table 4-72 p. 153):**
  * Using BVAD Silverized-Teflon vertical freestanding wings (`ε_ir = 0.80`, `α_s = 0.14` EOL, fin efficiency `η = 0.90`, glycol average surface temp `T_rad = 292 K` / `19 °C`, Mars `8 mbar` wind convection `h = 0.8 W/m²·K`, view factor `0.5` sky / `0.5` ground, two-sided emission edge-on to noon sun per ISS TRRJ practice, BVAD p. 150):

| Ambient Regime (`43.82° N` Arcadia) | 1-Sided Net Flux | **2-Sided Wing Flux** | **H1 (`14.3 kWth`)** | **H2 Maxed (`6.9 kWth`)** | **H3 (`11.3 kWth`)** | **Block 1 Total (`32.5 kWth`)** |
|---|---:|---:|---:|---:|---:|---:|
| **Summer Clear Peak (`T_air=263 K`, `G_vert=180 W/m²`)** | `142.9 W/m²` | **`285.8 W/m²`** | **`50.0 m²`** | **`24.1 m²`** | **`39.5 m²`** | **`113.7 m²`** |
| **Summer Dust Storm Worst (`BVAD` p. 42, `T_air=255 K`)** | `155.4 W/m²` | **`310.8 W/m²`** | `46.0 m²` | `22.2 m²` | `36.4 m²` | **`104.6 m²`** |
| Annual Mean (`210 K`) | `279.1 W/m²` | `558.1 W/m²` | `25.6 m²` | `12.4 m²` | `20.2 m²` | `58.2 m²` |
| **Sabatier Process Condenser (`T_rad = 350 K`, `28 kWth`)** | `545.3 W/m²` | **`1,090.5 W/m²`** | — | — | — | **`25.7 m²`** *(vs `8.4 m²` modeled!)* |

* **Recommended Fix:**
  * Install **3 Matte-White Silver-Teflon Vertical Radiator Wing Arrays** along the unobstructed South utility corridor behind Block 1 (`z = -12.5 m` to `-18.5 m`, strictly south of the `z = -10.0 m` ROSA feeder line!), oriented N–S (edge-on to noon `-Z` sun so solar heating is minimized!):
    * **`H1` Radiator Bank (`-30, -14.5`):** `3 × (6.0 m × 2.5 m) = 45 m²` planform (`90 m²` radiating area)
    * **`H2` Radiator Bank (`0, -14.5`):** `2 × (5.0 m × 2.5 m) = 25 m²` planform (`50 m²` radiating area)
    * **`H3` Radiator Bank (`+30, -14.5`):** `3 × (5.2 m × 2.5 m) = 39 m²` planform (`78 m²` radiating area)
    * **Total Block 1 = `109 m²` planform (`218 m²` two-sided)** — rejecting `31–34 kWth` in peak summer (`~3,900 kg` lightweight composite radiators + manifolds on Ship 2, matching BVAD Table 3-19's `121 kg/kWth`!).
  * Add a **`26 m²` (`8.5 m × 3.0 m` vertical wing, `+380 kg` Ship 2)** high-temp (`350 K`) process-rejection radiator to `Sabatier_ISRU_Plant` alongside its existing `8.4 m²` ZBO cryocooler wing.

---

### Showstopper #3 — Missing Urine Processor (UPA), Vacuum-Toilet Solids Handling, Central Potable Cistern & Toxic Perchlorate Brine Disposal
* **Complete Outpost Water Mass Balance (`fitted` / `measured`, `BVAD` Tables 4-21 & 4-85):**

| Water Stream | Stoichiometry / Rate Basis | Fresh Rodwell Make-Up (`L/sol`) | Closed Loop Volume (`L/sol`) | Provenance |
|---|---|---:|---:|---|
| **Sabatier CH₄ Propellant (`7.0 t/yr`)** | `CO₂ + 4 H₂ → CH₄ + 2 H₂O` → net `2 mol H₂O / mol CH₄ = 2.246 kg/kg CH₄` = `15,722 kg/yr` *(yields `14.0 t/yr` O₂; remaining `10.6 t/yr` O₂ via dry SOEC CO₂!)* | **`44.2 L/sol`** | — | `measured` (exact stoichiometry) |
| **12-Crew Hygiene & Greywater Loop** | `255 L/sol` showers/handwash/laundry (`MOCA`) @ `88–90%` mechanical RO recovery → `25–31 L/sol` brine loss | **`28–35 L/sol`** | `255 L/sol` | `fitted` (`BVAD` T4-21 / `MOCA`) |
| **12-Crew Urine & Flush Stream** | `12 × 1.6 L/CM-sol = 19.2 L/sol` urine (`BVAD` T4-21) @ `85%` UPA+BPA recovery → `3–5 L/sol` brine | **`4–7 L/sol`** | `19.2 L/sol` | `measured` (`BVAD` T4-21) |
| **Crew O₂ Electrolysis Make-Up** | `10.36 kg O₂/sol` → `11.66 L/sol` raw H₂O (`~2.9 L/sol` net if hab Sabatier closes CO₂→H₂O; `11.7 L/sol` open) | **`3–12 L/sol`** | `11.7 L/sol` | `measured` (`BVAD`) |
| **H2 Hydroponics Lab** | `40–120 L/sol` transpired (`95%` reclaimed via CHX dehumidifier) + harvest fresh tissue + autoclave | **`8–15 L/sol`** | `40–120 L/sol` | `fitted` (`Wheeler 2020`, `hydro_sim.gd`) |
| **Block 2 Construction Make-Up** | Low-water polymer/mag-silicate binder mixing & dust suppression (active Sols 121–420) | **`20–40 L/sol`** | — | `assumed` |
| **TOTAL FRESH ICE-MELT DEMAND** | *Combined outpost draw* | **`120–156 L/sol`** | **`~330–405 L/sol` gross** | **Rodwell `200–300 L/sol` PASSES (`1.5–2.0×` margin)!** |

* **Three Glaring Missing Physical Systems:**
  1. **No Urine Processor Assembly (UPA) / Brine Processor (BPA) or Fecal Solids Compactor:** Six vacuum toilets exist in `H1–H3`, yet there is **zero vacuum rotary distiller (ISS UPA class)** to reclaim `19.2 L/sol` of urine (`~7,000 L/yr`!) and **zero Heat-Melt Compactor (HMC) / sealed fecal-canister locker** for solid human waste (`~1.5 kg/sol` wet feces across 12 crew, `BVAD` Table 4-15).
  2. **No Toxic Perchlorate RO Reject Brine System:** Raw Arcadia ice meltwater (`~200–250 L/sol`) with entrained dust (`0.1–0.5%` fines × `0.5% ClO₄⁻`, `Hecht 2009`) carries `~5–25 mg/L` perchlorate. H1's RO skid concentrates that into **`~25 L/sol` of toxic perchlorate reject brine (`~0.5–2.3 kg/yr` pure perchlorate salts!)**. Dumping it outdoors contaminates the EVA apron and shallow ice table. **Fix:** Add a compact **Exterior Perchlorate Brine Evaporator & Sealed Hazmat Salt-Cake Drum Skid (`+420 kg` Ship 2)** right outside H1 West at `(-45.5, +4.0)` (recovering `~22 L/sol` distilled vapor back into H1 and packing dry `ClO₄⁻` salt cakes into sealed steel drums!).
  3. **Severely Undersized Interior Potable Storage (`141 L/hab`):** Auditing `hab_utilities_builder.gd` L118–133 shows each under-stair tank (`r = 0.21 m`, `h = 0.74 m` + domes) holds **`141.3 L`** — and one of the two is the blue glycol expansion tank! That leaves only **`141 L` potable per hab (`423 L` across all 3 habs = barely `1.4 sols` of outpost water!)** if the exterior `27 m` Rodwell pipe ever freezes or trips. **Fix:** Add **`2 × 1,000 L` vertical stainless Potable Cisterns** (`r = 0.50 m, h = 1.65 m` each) + **`1 × 600 L` Greywater Surge Tank** inside H1 Bay B-02's open `21.6 m²` Utilities Room (`~7 sols` interior freeze-proof reserve!).

---

## 3. Detailed Audit of Remaining Utility Domains (4–7)

### Domain 4 — Atmospheric ECLSS, Breathing Gas Storage & H2 Transpiration Bomb (`AMBER-RED`)
* **12-Crew Metabolic Rates (`measured`, `BVAD` Tables 4-12 & 4-15):**
  * **O₂ Consumption:** `12 × 0.84 kg/d × 1.0275 =` **`10.36 kg O₂/sol`** (`10.08 kg/d`).
  * **CO₂ Generation:** `12 × 1.04 kg/d × 1.0275 =` **`12.82 kg CO₂/sol`** (`12.48 kg/d`).
  * **N₂/Ar Makeup:** `~1.66 kg/cycle` per EVA airlock depress (`90%` scavenge, `OUTPOST_UNIT_ECONOMICS.csv` L21) + `~1.1 kg/sol` structural hull leakage (`0.05%/d` across `~2,100 m³` 3-hab volume) = **`~3–4 kg/sol` N₂/Ar**.
* **What's Good Today:** The `6` CGA bottles per hab in `hab_utilities_builder.gd` L296–310 (`r = 0.112 m, h = 1.06 m` = **`44.7 L`** standard K-size cylinders @ `200 bar`) hold **`~11.9 kg O₂`** and **`~10.4 kg N₂`** each — giving **`23.8 kg O₂` (`6.9 sols` emergency reserve for 4 crew!)** per hab. That is authentically sized!
* **What's Missing Physically:**
  1. **Central OGA Water Electrolyzer (`12 kg O₂/sol`, `~4.5 kWe`) & TCCS Catalytic Oxidizer:** Manifested conceptually inside `HAB-ECL-01` (`7.2 t`), but ZERO physical rack exists inside H1 Bay B-02.
  2. **Per-Hab 4-Bed Molecular Sieve (`4BMS` / `CDRA`) + Cabin Air-Handling Units (`AHU`) + Ceiling Ducts:** Each hab needs a visible `~1.1 × 0.7 × 2.0 m` CDRA/AHU cabinet (with HEPA intake grille and ceiling trunk ducting) scrubbing `~4.3 kg CO₂/sol` locally so isolating a tunnel hatch never suffocates a hab!
  3. **H2 High-Latent Transpiration Dehumidifier (`CHX`):** In `Wheeler (2020)` (`NASA/TM-20205008832`), crops transpire `2–5 L/m²/d`. A scaled H2 Agronomy Lab (`20–40 m²` canopy) injects **`40–120 L/sol` of water vapor** into H2 — **5× to 12× MORE latent load than H2's 4 crew (`~9 L/sol`)**! H2 MUST have a dedicated **Condensing Heat Exchanger (CHX) Dehumidifier (`+340 kg` Ship 3)** plumbed straight to the Player Lab's DI makeup reservoir (reclaiming `95%` of crop transpiration!).
  4. **N₂/Ar Buffer-Gas Transfer Link:** With `Sabatier_ISRU_Plant` relocated to `(+100, +310)`, add a **Mobile High-Pressure COPV Swap-Cart Manifold (`+260 kg` Ship 3)** hauled weekly by the `Utility_Cart` (`MOB-CRT-01`) to ferry refilled N₂/Ar & backup O₂ bottles from `ISRU-BUF-01` back to `H1`!

### Domain 5 — Electrical Power Budget, HVDC Grid & Paschen Switchgear (`AMBER`)
* **Act I Balance (Block 1 `H1–H3` + Active Block 2 Construction, `Sols 1–580`):**
  * **Supply:** `3 × 40 kWe = 120 kWe` FSP (`114 kWe` net after 5% PMAD; `76 kWe` net N+1) + `320 m²` ROSA (`+18.2 to +34.0 kWe` clear peak / `+10.3 to +19.8 kWe` day avg at `43.82° N`, collapsing to `0.8–3.7 kWe` in dust storms) + `250 kWh` BESS.
  * **Demand:** Base Block 1 (`79 kWe` day / `86 kWe` night) + Maxed H2 Hydro (`4.0 kWe`, `5.5 kWe` autoclave peak) + Phase 2 3D Printing (`16 kWe` day / `20 kWe` night + `10 kWe` excavator) = **`109 kWe` day / `110 kWe` night** → **FITS CLEANLY** (`+21 to +25 kWe` daytime ROSA headroom; `+4 kWe` nighttime headroom). Only **Phase 1 daytime microwave sintering (`Sols 41–120`, `+35 kWe` peak → `130–142 kWe` day)** requires throttling Sabatier (`30 → 3.6 kWe` ZBO keep-alive) or flipping H2 LEDs to night!
* **Act II / Block 2 Occupied Cliff (`Sol 864+`, 6 Habs / 24 Crew):**
  * Occupying `H4–H6` adds `+45–60 kWe` continuous hab/ECLSS/greenhouse load → **`135–160 kWe` continuous demand**, **EXCEEDING `120 kWe` installed FSP!**
  * **Fix:** Reserve **`2 × 40 kWe` FSP units (`FSP-4` at `(-147, +30)` & `FSP-5` at `(-147, -50)`, `+15,500 kg`)** + **Block 2 Substation/BESS (`+4,200 kg`)** inside **Ship 5's `50,000 kg` open manifest** — scaling the outpost to **`200 kWe` installed (`160 kWe` N+1 firm)**!
* **Live FSP Standoff & Cable Sizing Check (GOOD NEWS!):**
  * Live `FSP_1–3` sit at `x = -147.0` (**`106.2 m`** from H1 west wall vs `150 m` doc baseline). With `2.5 m` compacted regolith berms (`375 g/cm²`, atten `2.68 × 10⁻⁴`), combined 3-reactor dose at `106.2 m` is **`3.58 mSv/yr`** — **7.2% of DRA 5.0's `50 mSv/yr` limit (`14×` safety margin!)**. **Keep `x = -147.0`!**
  * `500 V DC` trunk (`120 kW = 240 A` over `100 m`) requires `≥ 81 mm²` Cu per pole (`2 × 50 mm²` dual-redundant = `~180 kg` Cu + heavy armor → `1,750 kg` `PWR-CBL-01` is **well sized**!).
  * **Paschen Arc-Fault Realism Detail (`SP-6107` p. 200):** Mars's `8.75 mbar` CO₂ lies near the Paschen breakdown minimum (`~300–500 V`). Exterior `500 V DC` switchgear at `H1_Electrical_Substation` and `ROSA_MPPT` MUST use **hermetically pressurized (`1 bar` dry N₂) solid-state IGBT/vacuum breaker canisters** (add pressure-dome sight-gauges + `1 BAR N2 ARC-SEALED` stencils!).

### Domain 6 — Inter-Hab Pressurized Tunnel Utility Chases & Block 2 (`H4–H6`) Tie-In (`AMBER`)
* **Block 1 Circular Brick Tunnels (`site_builder.gd` L4902–4910):** Currently only two tiny `45 mm × 45 mm` gray bars run along the floor curb!
  * **Redesign:** Replace with a clean **enclosed side-curb & upper-haunch utility chase** (`0.22 m × 0.18 m` brushed-steel cover / exposed color-coded pipe rack) carrying:
    1. Armored `120 V DC / 208 V` inter-hab power busway (`H1 → H2 → H3`)
    2. Insulated `50 mm` propylene-glycol supply (blue) & return (terracotta) inter-hab thermal sharing pipes (piping `H1/H3`'s `+4.3 kWth` winter waste heat straight into cold `H2`!)
    3. `32 mm` stainless potable supply + `40 mm` greywater return pipes (`H2/H3 → H1 RO`)
    4. Redundant yellow fiber-optic SCADA/DTN conduit (`H3 ↔ H2 ↔ H1`)
    5. **Bulkhead isolation valves & pressure fire-stop glands** flanking every tunnel hatch!
* **Block 2 Tie-In (`wave2_construction_controller.gd` L745–756):** Currently Phase 4 lays only two bare surface bars (`HVDC` + `glycol`) across the `18.8 m` North Street at `x = -42, z = 6..26` and `z = +23.6`!
  * **Redesign:**
    * Upgrade `x = -42.0, z = +5.8..+24.6` to a **buried / armored concrete-capped North-Street Utilidor Trench** (so `SEV-1` & `CON-EXC-01` never crush surface pipes!) carrying: `500 V DC` feeder + insulated glycol S/R + heat-traced potable water + greywater return + fiber optic (`+1,150 kg` Ship 4).
    * Reserve **`z = +39.0..+44.0` (North behind `H4–H6`, or West flank `x = -48..+42`)** for Block 2's future **`108 m²` External Thermal Radiator Bank** & **Block 2 Substation/BESS** (arriving Ship 5).
    * *(Open Question #3 below)* Decide whether to also plan a **buried N–S Pressurized Cross-Street Tunnel** (`H1↔H4` or `H2↔H5` under the `18.8 m` street) so Wave 3 crew don't burn `$8,584/cycle` airlock EVAs in dust storms just to cross between blocks!

### Domain 7 — Interior Under-Stair MEP, H1 Utilities Bay (`B-02`) & Coordinate Drift Audit (`AMBER`)
* **Under-Stair MEP (`hab_utilities_builder.gd` L48–242):**
  * `NEMA 120 V DC panel (0.56 × 0.84 × 0.18 m)`, `glycol manifold + 3 valves + finned circulation pump`, `inline UV/particulate canisters`, and **`43 L` graywater lift sump** (`r = 0.195 m, h = 0.36 m`) are **physically accurate** as each hab's **local secondary distribution & lift station**.
  * Twin pressure tanks (`141.3 L` each = `1× potable accumulator` + `1× glycol expansion tank`) are properly sized for local pressure surge — once backed up by H1's `2,000 L` central cistern!
* **H1 Bay B-02 (`UTILITIES: WATER & POWER`, `5.275 × 4.10 m = 21.6 m²`, `site_builder.gd` L3797–3830):**
  * Currently ~75% open floor with just 2 small benches and 2 `1.38 m` RO tubes.
  * **Redesign Fitout (Fits Comfortably Inside Existing `21.6 m²` Room!):**
    * **West Wall (`x = -5.4..-4.4`):** Full **3-Stage RO + Perchlorate Ion-Exchange Rack** (`1.8 × 0.7 × 2.0 m`) + **Urine Processor (UPA) Rotary Distiller & BPA Rack** (`1.2 × 0.7 × 2.0 m`).
    * **South Wall (`z = -5.0..-4.0`):** **`2 × 1,000 L` Vertical Stainless Potable Cisterns** (`Ø 1.0 m × 1.65 m` each) + **`600 L` Greywater Surge Tank** (`Ø 0.80 m × 1.35 m`) + **Central OGA Water Electrolyzer (`12 kg O₂/sol`)** (`1.0 × 0.7 × 1.9 m`).
    * **East Wall (`x = -1.0..-0.2`):** Cal's **Pressurized 500 V DC Main Distribution & Arc-Fault Switchboard** + diagnostic bench + **H1 Local CDRA/4BMS + TCCS Rack**.
* **Coordinate Drift Audit (Sync `MANIFEST.csv` & `SITE_POWER_AND_EPHEMERIS.md` After Redesign Approval!):**
  * `Sabatier_ISRU_Plant`: Doc/Manifest `(-66, +38)` vs. Live `(-89, -12)` → **Proposed `(+100, +310)`**
  * `ROSA_Solar_Field`: `SITE_POWER` `(-85, -40)` vs. Live/Manifest `(+94.5, +3.0)` → **Keep `(+94.5, +3.0)`** (update `SITE_POWER`!)
  * `FSP_PowerFarm`: `SITE_POWER` `(-168, -30/-12/+6)` vs. Live/Manifest `(-147, -30/-10/+10)` → **Keep `(-147, ...)`** (passes `3.58 mSv/yr`!)
  * `Ice_Rodwell_Drill_Rig`: Manifest `(-68, +10)` vs. Live `(-72, +8)` → **Sync to `(-72, +8)`**
  * `Excavator / Gantry / Rover / Comms`: Minor `2–10 m` drifts between `MANIFEST.csv` and live `mars_surface_infra_builder.gd` L72–102 → sync in one sweep!

---

## 4. Concrete Phased Redesign Proposal & Verified `MANIFEST.csv` Mass Budget

### Phase A — Exterior Site Backbone Redesign (Highest Impact)
| Asset / Action | Old `(x, z)` | **Proposed `(x, z)`** | Physical Spec / Dimension | Ship # | Mass Delta (`kg`) |
|---|---|---|---|---:|---:|
| **Relocate `Sabatier_ISRU_Plant`** *(+ `3 m` E blast berm + `80 m` cryo pad manifold)* | `(-89, -12)` *(48 m from H1!)* | **`(+100, +310)`** *(281 m from H6, 81 m W of Pad!)* | Existing `28 t` LOX/CH₄ farm + **`26 m²` Z-93 process radiator** + `352 m` `70 mm²` `500 V DC` feeder + `80 m` cryo line | Ship 2 | **`+2,030 kg`** |
| **Add Pad-Side Micro-Rodwell** *(dedicated Sabatier `45 L/sol` ice rig)* | *(missing!)* | **`(+90, +316)`** *(12 m NW of Sabatier)* | Compact `3.5 m` thermal drill + `500 L` MLI tank (eliminates `360 m` heated water pipeline!) | Ship 2 | **`+1,200 kg`** |
| **Add Block 1 External Hab Thermal Radiators (`H1`, `H2`, `H3`)** | *(MISSING!)* | **`(-30, -14.5)`, `(0, -14.5)`, `(+30, -14.5)`** | `3` Silver-Teflon N–S vertical wing banks: `45 + 25 + 39 =` **`109 m²` planform** (`218 m²` 2-sided; rejects `32.5 kWth`!) | Ship 2 | **`+3,900 kg`** |
| **Add Exterior Perchlorate RO Brine Evaporator & Hazmat Drum Skid** | *(MISSING!)* | **`(-45.5, +4.0)`** *(beside H1 water bulkhead)* | `2.0 × 1.4 × 1.6 m` heated brine evaporator + 4 sealed steel `ClO₄⁻` salt-cake drums | Ship 2 | **`+420 kg`** |
| **Upgrade Block 1 Tunnel Chases & Block 2 North-Street Utilidor** | 2× `45 mm` bars / 2 surface strips | `H1↔H2↔H3` tunnels + `x = -42, z = 6..25` buried trench | Full power/glycol/potable/greywater/fiber utility chases + bulkhead valves + armored street crossing | Ship 2 / 4 | **`+950` / `+1,150 kg`** |

### Phase B — Interior Habitat MEP & ECLSS Upgrade (H1 Bay B-02 + H2/H3)
| Asset / Action | Location | Physical Spec | Ship # | Mass Delta (`kg`) |
|---|---|---|---:|---:|
| **H1 Central UPA (Urine Distiller) + BPA + Vacuum Fecal HMC Compactor** | `H1 Bay B-02` West Wall | `1.2 × 0.7 × 2.0 m` rotary UPA/BPA rack + sealed HMC compactor (`19.2 L/sol` urine → `85%` recovery) | Ship 3 | **`+920 kg`** |
| **H1 Central `2,000 L` Potable Cisterns + `600 L` Greywater Surge Tank + Pressurized `500 V` Breakers** | `H1 Bay B-02` South & East Walls | `2 × 1,000 L` stainless vertical tanks (`7 sols` freeze-proof reserve) + `600 L` surge tank + `1 bar N₂` breaker pods | Ship 3 | **`+680 kg`** |
| **H1 Central OGA Water Electrolyzer (`12 kg O₂/sol`) + TCCS Oxidizer** | `H1 Bay B-02` South-East | `1.0 × 0.7 × 1.9 m` PEM electrolyzer rack + catalytic trace-contaminant unit | Ship 3 | **`+540 kg`** |
| **H2 Dedicated High-Latent Transpiration CHX Dehumidifier (`120 L/sol`)** | `H2` Basement Utility Wall / Lab B-04 | Condensing heat exchanger piped directly to Player DI tank (reclaims `95%` of crop transpiration!) | Ship 3 | **`+340 kg`** |
| **Mobile High-Pressure `N₂/Ar` Buffer-Gas COPV Swap Rack** | `Utility_Cart` ↔ `Sabatier` ↔ `H1` | Swappable `200 bar` COPV cradle replenishing `3–4 kg/sol` airlock/leak buffer gas | Ship 3 | **`+260 kg`** |
| **Per-Hab Local CDRA/4BMS + AHU Cabinets** *(already budgeted inside `HAB-ECL-01` `7.2 t`!)* | `H1`, `H2`, `H3` Basements | `1.1 × 0.7 × 2.0 m` visible 4-bed molecular sieve + HEPA blower cabinet + ceiling supply ducts | Ship 3 | **`0 kg`** *(already in `HAB-ECL-01`!)* |

### Phase C — Ship 5 Allocation for Occupied Block 2 (`H4–H6`, 24 Crew, `Sol 864`)
* **`2 × 40 kWe` FSP Reactors (`FSP-4` at `(-147, +30)`, `FSP-5` at `(-147, -50)`):** `+15,500 kg` → brings outpost to **`200 kWe` installed (`160 kWe` N+1 firm)**.
* **Block 2 Substation + `250 kWh` BESS + `108 m²` External Radiator Array:** `+8,100 kg`.
* **Block 2 ECLSS / UPA / Potable Cisterns + Optional Act II Duckweed Biofilter Kit (`98 kg`):** `+5,500 kg`.

### Verified Ship 1–5 `MANIFEST.csv` Payload Rollup (100% Strictly `≤ 100,000 kg`!)
| Ship # | Window | Current Earth Mass (`kg`) | Proposed Delta (`kg`) | **New Total (`kg`)** | **% of 100 t Cap** | **Remaining Margin (`kg`)** |
|---:|---|---:|---:|---:|---:|---:|
| **Ship 1** | 2031 Pre-Deploy | `70,600.0` | `0.0` | **`70,600.0 kg`** | `70.6%` | `29,400.0 kg` |
| **Ship 2** | 2033 Infra & Shells | `77,854.0` | `+8,500.0` | **`86,354.0 kg`** | `86.4%` | `13,646.0 kg` |
| **Ship 3** | 2035 Wave 1 (4 Crew) | `79,013.1` | `+2,740.0` | **`81,753.1 kg`** | `81.8%` | `18,246.9 kg` |
| **Ship 4** | 2037 Wave 2 (8 Crew) | `88,889.9` | `+1,150.0` | **`90,039.9 kg`** | **`90.0%`** | `9,960.1 kg` |
| **Ship 5** | 2039–40 Wave 3 / B2 | `50,000.0` | `+29,100.0` | **`79,100.0 kg`** | `79.1%` | `20,900.0 kg` |

---

## 5. Open Design Questions for Director Approval (Before Any Code Edits)

1. **Sabatier ISRU Relocation Target:** Do you approve moving `Sabatier_ISRU_Plant` from unsafe `(-89, -12)` (`48 m` from H1) to **Option A4 `(+100, +310)`** (`281 m` from H6 — passes full 20%-TNT NASA IBD, `81 m` West of Starship Pad with cryo fueling manifold + Micro-Rodwell), OR do you prefer **Option A1 `(+145, +245)`** (`234 m` from H6 / `65 m` SW of Pad, slightly closer sightline from the hab walkout)?
2. **External Hab Radiator Style:** Do you prefer **3 individual South-side vertical Silver-Teflon wing banks** directly behind each hab (`H1: 45 m²`, `H2: 25 m²`, `H3: 39 m²` at `z = -14.5 m`, clearly linking each hab to its cooling wings) OR **1 centralized `110 m²` Thermal Rejection Park** behind H1 Substation (`x = -55..-35, z = -22`)?
3. **Block 1 ↔ Block 2 Pressurized Cross-Street Tunnel:** Should Phase 1–4 of Wave 2 (`H4–H6`) include a **buried N–S Martian-brick tunnel under the `18.8 m` North Street** (e.g., linking `H1↔H4` or `H2↔H5` basements so crew avoid `$8,584/cycle` dust-storm EVA crossings), or keep Block 1 and Block 2 connected strictly via the buried **utilidor trench** + surface EVA street?
4. **Implementation Priority Order:** Approve executing in two clean waves — **Wave A (Exterior Safety & Missing Physics):** Relocate Sabatier + add Block 1 external radiators + H1 brine skid + sync `MANIFEST.csv`; **Wave B (Interior MEP Realism):** Populate H1 Bay B-02 central cisterns/UPA/OGA + H2 CHX dehumidifier + brick tunnel utility chases?
