# Construction Power, Thermal Glycol, Greywater Duckweed & Basalt Kiln Math

**Project:** Watney Protocol — Arcadia Planitia Outpost (Block 1 `H1–H3` + Wave 2 Block 2 `H4–H6`)  
**Site Anchor:** Real HiRISE Terrain (`43.82184° N, 206.18077° E`, Arcadia Planitia; note earlier `SITE_POWER_AND_EPHEMERIS.md` draft used `39.8° N, 202.1° E` — all solar curves below are recomputed at the exact locked HiRISE latitude `43.82184° N`)  
**Provenance Convention:** Strict `docs/PROVENANCE.md` tags (`measured` | `fitted` | `assumed` | `placeholder`) on every quantitative parameter.  
**Cross-References:** `docs/science/SITE_POWER_AND_EPHEMERIS.md`, `docs/science/MARS_OUTPOST_COST_ACCOUNTING.md`, `docs/science/OUTPOST_UNIT_ECONOMICS.csv`, `docs/MANIFEST.csv`, `docs/design/HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md`, NASA BVAD Rev2 (`research/02-life-support-esm-reliability/Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf`).

---

## Executive Summary (Four Direct Answers)

| # | Question | Bottom-Line Engineering Verdict |
|---|---|---|
| **1** | **Day vs. Night Grow Lights vs. 3D Printing + ROSA Solar** | **Run grow lights during DAYLIGHT for ~75% of the mission** (all clear-weather periods including Phase 2 3D printing). Why: the `320 m²` ROSA field adds **`+18.2 to +34.0 kWe` peak (`+10.3 to +19.8 kWe` daytime avg)** during clear skies, while the ICON-class lavacrete gantry (`CON-PRT-01`, `16–20 kWe`) prints **24/7** to prevent cold joints — and the entire maxed H2 Player Lab draws only **`3.5–4.5 kWe` (`3–4%` of FSP)**. Daytime clear-sky operation captures Meridian's **27% cheaper TOU rate (`$106.63/kWh` vs `$146.04/kWh` FSP)**. **Flip to NIGHTTIME grow lights ONLY during:** (a) **Phase 1 daytime microwave sintering (`CON-SINT-01`, `+25–45 kWe` daytime peaks, Sols 41–120)** or **1 FSP offline (`80 kWe` N+1)**, and (b) **dust storms (`τ = 2–4`)**, where ROSA collapses to `0.8–3.7 kWe` and nighttime LED waste heat (`~4 kWth`) directly offsets `-75 °C` hab heating 1:1. |
| **2** | **What Is the Glycol For?** | Closed-loop **50–60% propylene glycol / water** (`−45 °C` to `−51 °C` freeze point, food-grade non-toxic inside habs unlike ISS toxic ammonia `NH₃`) is the habs' **thermal transport blood**: (1) dumps `40+ kWth` of internal ECLSS/server/LED/crew heat out to external radiators without freezing solid at `-60 °C` to `-90 °C` night air; (2) harvests H3 server & H2 LED waste heat to warm cold floors, airlocks, and potable tanks; and (3) runs the Rodwell downhole heat exchanger (`WTR-ROD-01`) inside `-65 °C` glacial ice without bursting pipes during a pump trip. *(FSP nuclear reactors themselves use high-temp liquid metal `NaK` / alkali heat pipes at `450–900 K`, not glycol.)* |
| **3** | **Greywater & Duckweed (*Lemna* / *Wolffia*) Tanks** | **Potable water tanks CANNOT directly hold greywater** (strict cross-contamination barrier), **BUT** routing `H1–H3` shower/handwash/laundry greywater (**`~216–300 L/sol`**, baseline **`255 L/sol`**) through a **player-managed Duckweed (*Lemna minor* / *Wolffia arrhiza*) POND pre-polishing raceway** (`~2.55–3.8 m²`, `638 L` @ `2.5-sol` HRT — fits on **one stacked 2-tier rack!**) upstream of Mateo's UV/RO polisher is **A+ real NASA/ESA MELiSSA science**. It strips N/P/urea, cuts RO biofilm fouling by up to **97%** (NASA POND `measured`), yields **`~36 g dry biomass/sol` (`~12 g protein/sol`)**, and saves **`$212–$275/L`** on rescued water — while creating awesome grounded failure modes (**ISS surfactant soap at `450–639 mg/L` kills duckweed** unless crew switches to plant-safe biodegradable soap!). |
| **4** | **Basalt Kiln Electricity Cost (Honest Unit Economics)** | Thermodynamic minimum to melt `-63 °C` Martian basalt to `1,350 °C` is **`0.523 kWh/kg`** (`fitted`). A small batch Mars electric induction kiln + centrifugal spinner draws **`1.20–2.20 kWh/kg`** (baseline **`1.70 kWh/kg`**, `assumed`). At Meridian's tariffs, **kiln electricity alone costs `$181.27/kg` (`$5.14/plug`) on Daytime TOU (`$106.63/kWh`)** or **`$247.28/kg` (`$7.01/plug`) on Blended Power (`$145.46/kWh`)** — and **`~$7.87–$9.74/plug`** including labor & kiln wear. Compared to Earth volume-limited rockwool at **`$8,036.37/kg` (`$227.70/plug`)**, in-situ basalt wool is still **`95.7%–96.5%` (`23×–29×`) cheaper**! A `10 kg` batch (`~353 plugs`, ~10 months of H2 supply) takes **`17 kWh` over a `2-hr` midday ROSA run (`8.5 kWe` kiln draw)** for **`$1,813` TOU electricity** vs. **`$80,364`** Earth freight. |

---

## 1. Power Curve Math: 3D Printing & Sintering vs. ROSA Solar vs. Plant Grow Lights

### 1.1 Supply Side — FSP Nuclear Baseload + `320 m²` ROSA Solar at `43.82184° N`

1. **Primary Nuclear Baseload (`PWR-FSP-01`, Ship 1 `MANIFEST.csv`):**
   - `3 × 40 kWe` NASA Kilopower/FSP Brayton units = **`120.0 kWe` installed** (`measured` NASA FSP 40 kWe architecture; **`80.0 kWe` N+1 firm** if 1 unit trips/refuels; `~114 kWe` net delivered after ~5% HVDC PMAD/transformer losses).
   - Output is **flat 24/7**, independent of season, latitude, or dust storms (`2,880 kWh/sol` gross nameplate; `1,870 kWh/sol` actual average utilization in `OUTPOST_UNIT_ECONOMICS.csv` row 11 before Block 2 construction).
   - **Buffer (`PWR-BESS-01`):** `250 kWh` Li-ion BESS at H1 Substation (`~80–100 kWe` peak discharge rate) handles short motor starts, autoclave pulses, and `1–2 hr` peak clipping.

2. **Supplemental Roll-Out Solar Array (`PWR-ROSA-01`, Ship 1 `MANIFEST.csv`):**
   - `4 × 80 m² = 320 m²` active blanket area, fixed **`40°` South tilt**, 28% IMM3J triple-junction cells × 0.80 net derate (packing factor, MPPT, dust film) = **`22.4%` net array-to-bus efficiency** (`fitted`, matching `SITE_POWER_AND_EPHEMERIS.md`).
   - Recomputed across the full Martian year at the locked HiRISE site (**`43.82184° N, 206.18077° E`**, obliquity `25.1919°`, sol = `24.65979 h`, perihelion `L_s = 250.99°`, `e = 0.0934`, two-stream dust optical depth `τ`):

| Season / Condition (`43.82184° N`) | `L_s` | Dust `τ` | Day Length | Noon Sun El. | TOA Flux (`W/m²`) | Peak Tilted `G_t` (`W/m²`) | **ROSA Peak (`kWe`)** | **Daytime Avg (`kWe`)** | **Daily Yield (`kWh/sol`)** | 24-h Avg (`kWe`) | Provenance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Sol 1 Arrival** (`2037-12-17`) | `346.9°` | `0.4` | `11.60 h` | `40.6°` | `585.2` | `412.9` | **`29.6 kWe`** | **`17.4 kWe`** | **`201.8`** | `8.18` | `fitted` |
| **N. Vernal Equinox** | `0.0°` | `0.4` | `12.33 h` | `46.2°` | `560.8` | `420.3` | **`30.1 kWe`** | **`17.5 kWe`** | **`216.3`** | `8.77` | `fitted` |
| **N. Summer Solstice** *(aphelion)* | `90.0°` | `0.3` | `16.01 h` | `71.4°` | `495.9` | `413.5` | **`29.6 kWe`** | **`15.7 kWe`** | **`251.3`** | `10.19` | `fitted` |
| **N. Autumn Equinox** | `180.0°` | `0.4` | `12.33 h` | `46.2°` | `633.5` | `474.7` | **`34.0 kWe`** | **`19.8 kWe`** | **`244.3`** | `9.91` | `fitted` |
| **N. Winter Solstice (Clear)** *(near perihelion)* | `270.0°` | `0.5` | `8.65 h` | `21.0°` | `706.6` | `254.6` | **`18.2 kWe`** | **`10.3 kWe`** | **`88.8`** | `3.60` | `fitted` |
| **Regional Dust Storm** (Winter) | `270.0°` | `2.0` | `8.65 h` | `21.0°` | `706.6` | `51.4` | **`3.7 kWe`** | **`1.8 kWe`** | **`15.6`** | `0.63` | `fitted` |
| **Global Dust Storm** (Winter) | `270.0°` | `4.0` | `8.65 h` | `21.0°` | `706.6` | `10.8` | **`0.8 kWe`** | **`0.3 kWe`** | **`2.8`** | `0.11` | `fitted` |

*Physics takeaway:* Moving north from `39.8° N` to our real HiRISE coordinates **`43.82° N`** shrinks winter solstice daylight to `8.65 h` (`21.0°` noon elevation) and stretches summer solstice to `16.01 h`. Across clear skies (spring through autumn), ROSA delivers a rock-solid **`~30–34 kWe` midday peak** and **`~16–20 kWe` daytime average**, collapsing by **80–97%** during dust storms.

---

### 1.2 Demand Side — Orders of Magnitude Across Every Subsystem

| Load Category | Subsystem / Asset ID | Day Draw (`kWe`) | Night Draw (`kWe`) | Duty / Flexibility | Provenance & Source |
|---|---|---:|---:|---|---|
| **Base Outpost (Block 1)** | `H1–H3` ECLSS, OGS, CDRA, HVAC, lighting, H3 compute/comms | `36.0` | `42.0` | Continuous; `+4–8 kWe` night trace/airlock/shell heat at `-70 °C` *(420 t lavacrete/hab = `~353 MJ/K` thermal mass → `<0.5 °C` night drift)* | `fitted` (`SITE_POWER_AND_EPHEMERIS.md`, `MOCA`) |
| **Base Outpost** | Rodwell Ice Extraction (`WTR-ROD-01`) + insulated pipe | `8.0` | `8.5` | Continuous (slight extra trace heat at night) | `fitted` (`OUTPOST_UNIT_ECONOMICS.csv` L15) |
| **Base Outpost** | Sabatier + SOEC ISRU Propellant Plant (`ISRU-SAB-01`) + ZBO | `30.0` | `30.0` | **Throttable (`30 → 3.6 kWe` ZBO keep-alive)** during power crunches! | `fitted` (`SITE_POWER_AND_EPHEMERIS.md`) |
| **Base Outpost** | `SEV-1` Rover charging + PMAD substation losses | `5.0` | `5.5` | Semi-flexible (rover charges between EVAs) | `assumed` |
| **Subtotal: Base Outpost** | *Excludes H2 Hydro & Block 2 Construction* | **`79.0 kWe`** | **`86.0 kWe`** | *Night base is `+7 kWe` higher due to `-70 °C` ambient!* | `fitted` |
| **Block 2 Construction** | **Phase 1: Microwave Regolith Sinterer (`CON-SINT-01`)** (Sols 41–120) | **`35.0 kWe`** *(25–45)* | `0.0` | **Daytime teleop shifts only** (`~0.70 kWh/kg` @ 50% magnetron eff. to `1,100 °C` basalt melt) | `fitted` (NASA MSFC microwave sintering; `HAB1_AND_WAVE2`) |
| **Block 2 Construction** | **Phase 2: ICON-Class Lavacrete 3D Gantry (`CON-PRT-01`)** (Sols 121–420) | **`16.0 kWe`** *(35 peak)* | **`20.0 kWe`** | **Runs 24/7 continuous** to prevent cold joints; night adds `~4 kWe` heated binder/nozzle jacket | `measured`/`fitted` (ICON Vulcan II `~16 kWe` nom / `35 kWe` peak + Mars thermal jacket) |
| **Block 2 Construction** | Excavator (`CON-EXC-01`) + Hauler (`CON-HAUL-01`) Battery Charging | `12.0` *(10–15)* | `4.0` | Flexible — prefers daytime ROSA charging between teleop runs | `assumed` |
| **H2 Player Lab** | **Early Alpha** (1–2 NFT racks + 1 DWC + pumps) | **`0.5–1.0`** | *(or night)* | **`0.4–0.8%` of FSP!** Negligible grid impact | `measured` (`hydro_sim.gd`) |
| **H2 Player Lab** | **Maxed Mid-Alpha** (6× 2-tier NFT = 12× 154 W LEDs + 4× 40 L DWC @ 190 W + pumps + 30% dehumid/HVAC) | **`4.0 kWe`** *(5.5 peak w/ autoclave)* | *(or night)* | **`3.3%` of FSP**, **`13–22%` of ROSA peak**. Flexible `14–16 h` photoperiod! | `fitted` (`hydro_sim.gd`, `MOCA`) |

---

### 1.3 Net Grid Balance & The Honest Day-vs-Night Grow-Light Verdict

Comparing **Total Supply (`114 kWe` net FSP + ROSA daytime avg)** against **Total Demand (Base + Construction + `4.0 kWe` Maxed H2 Hydro Lab)** across all operational regimes:

| Operational Regime | **Daytime Supply** *(FSP net + ROSA avg)* | **Daytime Load** *(Base + Const. + LEDs if Day)* | **Day Margin** | **Nighttime Supply** *(FSP net)* | **Night Load** *(Base + Const. + LEDs if Night)* | **Night Margin** | **Optimal LED Schedule & Cost** |
|---|---:|---:|---:|---:|---:|---:|---|
| **A. Sol 1–40 (Pre-Construction, Clear)** | `131.4 kWe` | `83.0 kWe` | **`+48.4 kWe`** | `114.0 kWe` | `90.0 kWe` | `+24.0 kWe` | **DAYTIME** — captures **`$106.63/kWh` TOU** (-27% vs `$146.04` FSP night) |
| **B. Phase 1 Sintering (Sols 41–120, Clear)** *(Sinterer `35 kWe` + Exc `12 kWe` daytime)* | `131.5 kWe` | **`130.0 kWe`** *(peaks `142 kWe`!)* | **`+1.5 kWe` (TIGHT / BESS clip)** | `114.0 kWe` | `94.0 kWe` | **`+20.0 kWe`** | **NIGHTTIME (or ISRU throttle)** — sintering eats 100% of ROSA daytime surplus! |
| **C. Phase 2 3D Printing (Sols 121–420, Clear Equinox/Summer)** *(Printer `16–20 kWe` 24/7 + Exc `10 kWe` day)* | `129.7–133.8 kWe` | `109.0 kWe` | **`+20.7 to +24.8 kWe`** | `114.0 kWe` | `110.0 kWe` | **`+4.0 kWe` (TIGHT!)** | **DAYTIME!** Printer runs 24/7, night has `+4 kWe` extra printer+hab heat & zero ROSA → Day has **5× more headroom** AND **27% cheaper TOU**! |
| **D. Winter Solstice Clear (`L_s=270°`, `τ=0.5`)** *(Phase 2 3D Printing)* | `124.3 kWe` | `109.0 kWe` | **`+15.3 kWe`** | `114.0 kWe` | `110.0 kWe` | `+4.0 kWe` | **DAYTIME (8.65 h core) + shoulder**, unless dust storm hits |
| **E. Dust Storm (`τ = 2.0–4.0`, Winter)** *(Sintering paused; Printer `20 kWe` 24/7)* | `114.3–115.8 kWe` | `103.0 kWe` | `+11.3 kWe` | `114.0 kWe` | `106.0 kWe` *(ISRU throttled)* | `+8.0 kWe` | **NIGHTTIME!** ROSA dies (`0.3–1.8 kWe`), TOU discount vanishes, and `4 kWe` night LEDs dump `4 kWth` heat directly into H2 during `-75 °C` nights (1:1 cabin-heater credit)! |
| **F. N+1 Contingency (1 FSP Offline → `76 kWe` net)** *(ISRU throttled to `3.6 kWe` ZBO)* | `93.4 kWe` | `66.6 kWe` *(const. paused)* | **`+26.8 kWe`** | `76.0 kWe` | `65.6 kWe` | `+10.4 kWe` | **DAYTIME** — ROSA is life-saving headroom while 1 reactor is down! |

**Verdict for Samuel:**
1. **Your instinct was dead right!** Running grow lights **during daylight** is strictly better on both **grid margin** and **cost (`$106.63/kWh` TOU vs `$146.04/kWh` night FSP)** during **~75% of the mission**, including the entire 300-sol Phase 2 lavacrete 3D-printing run (`CON-PRT-01`). Because lavacrete 3D printing must run **24/7** (`16 kWe` day / `20 kWe` cold night) to prevent structural cold joints between layers, **nighttime is actually tighter than daytime** during Phase 2 once ROSA's `+16 to +34 kWe` disappears!
2. **Where nighttime scheduling DOES win** is much sharper and more interesting for gameplay than a static "always print day / always grow night" rule:
   - **Phase 1 Microwave Sintering (`Sols 41–120`):** Daytime sintering (`+35 kWe` avg / `+45 kWe` peak) + earthmoving (`+12 kWe`) consumes **100%+ of ROSA**, pushing daytime load to `130–142 kWe` while nighttime load sits at just `90 kWe`. Shifting H2 LEDs to night during Phase 1 avoids tripping BESS peak limits (or forcing Cal to throttle Sabatier propellant production).
   - **Regional / Global Dust Storms (`τ ≥ 2.0`):** ROSA evaporates (`0.3–1.8 kWe`), Meridian suspends the Daytime TOU tariff, and running H2's `4 kWe` grow bars overnight turns the lab into a **co-generation space heater** offsetting electric resistance heating during `-75 °C` Martian nights.
3. **Order-of-Magnitude Reality Check:** Even a **maxed 6-rack H2 lab (`~4.0 kWe`)** is only **3.3%** of the `120 kWe` nuclear plant (and **0.5–1.0 kWe** in early Alpha). Player LEDs will never black out Arcadia on their own — what they *do* feel sharply is **Cal's electricity invoice** (`$106.63/kWh` clear-sky TOU vs `$146.04/kWh` night/storm FSP = **~$39/kWh** saved, or **`~$2,300/sol` saved** at `60 kWh/sol` lab draw!). *(Note: in a future pass on `HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md` §5.1, shift the framing from "always night" to **Dynamic Photoperiod Scheduling**: Day TOU by default, flipping to Night during Phase 1 sintering peaks & winter dust storms.)*

---

## 2. What Is the Glycol For? (Plain-English Mars Thermal Engineering)

You see **55-gallon propylene glycol drums** (`H1-BULK-01`) and **color-coded blue supply / terracotta return thermal manifolds** (`hab_utilities_builder.gd`) throughout Hab 1–3, plus a closed thermal loop at the Rodwell ice rig (`WTR-ROD-01`). Here is what they actually do — and why pure water would destroy the base on Night 1.

### 2.1 The Core Problem: Habs Overheat Inside, While Pipes Freeze Solid Outside
* **Inside the habs (`+21 °C`), you are inside a thermos bottle.** Mars's `8 mbar` CO₂ atmosphere is 125× thinner than Earth's air — almost a vacuum — so natural convection carries away very little heat. Meanwhile, `H1–H3` continuously generate **`~36–45 kWth` of internal waste heat** (`fitted`: ECLSS fans/pumps, H3's compute/comms servers, H2's grow-light LEDs & dehumidifiers, and `12 crew × ~120 W` body heat). Without active cooling, the habs would bake to sauna temperatures even when it is `-70 °C` outside.
* **Outside the habs (`-60 °C` to `-90 °C` nights), pure water freezes instantly and bursts steel pipes.** On the ISS, NASA uses **pure water** inside the cabin (safe to breathe if it leaks) coupled via a titanium heat exchanger to **toxic anhydrous ammonia (`NH₃`, freeze point `-77.7 °C`)** outside in the external radiators (`measured`, NASA ATCS).
* **On a Mars surface outpost, NASA switches the intermediate/external hab loop to a 50–60% Propylene Glycol / Water mixture (`1,2-propanediol`):**
  * **Freeze Point:** **`−45 °C` to `−51 °C`** (60% propylene glycol / 40% water forms a slush rather than expanding ice down to `−55 °C`, preventing burst pipes even during brief pump trips; `measured` engineering fluid property).
  * **Crew Safety:** Propylene glycol is **GRAS / food-grade non-toxic** (unlike automotive ethylene glycol or ISS ammonia). A leaking manifold flange in Hab 1 Basement makes a sticky puddle instead of killing the crew — which is also why NASA BVAD Table 4-22 (p. 89 `measured`) literally lists `1,2-propanediol (propylene glycol)` at `70.6 mg/L` (`14.2%` of total organics) as a routine trace constituent in spacecraft cabin humidity condensate!

### 2.2 The Three Specific Jobs Glycol Does at Arcadia Outpost
1. **Hab Heat Rejection to External Radiators (ATCS):** Pumps warm `~25–35 °C` glycol (`terracotta return`) from H1/H2/H3 cabin heat exchangers and H3's server racks out through hull penetrations to external white Z-93 / Silver-Teflon radiator panels, rejecting excess heat to the cold Martian sky and returning chilled `~5–10 °C` glycol (`blue supply`).
2. **Waste-Heat Harvesting & Distribution:** During `-75 °C` Martian nights or dust storms, motorized 3-way valves divert warm glycol **away from the external radiators** and circulate H3's server heat (`~8–10 kWth`) and H2's LED/dehumidifier heat into cold perimeter floors, EVA airlock vestibules, and potable water storage tanks — saving several kWe of electric resistance heating.
3. **Subsurface Rodwell Melting Loop (`WTR-ROD-01`):** Tapping the shallow Arcadia glacial ice sheet (`-65 °C` ground temperature) requires pumping hot fluid down a borehole coil to melt a subsurface water cavern. If you pumped pure water downhole and a pump tripped for 15 minutes, the downhole heat exchanger would freeze solid and shatter. Circulating **heated propylene glycol** down the closed primary coil keeps the melt well restartable after any power hiccup.

*(Clarification on Nuclear FSP Radiators: The `3 × 40 kWe` FSP nuclear reactors themselves reject `~120 kWth` each at **`450–600 K` (`177–327 °C`)** — far above glycol's boiling/decomposition limit — so the FSP radiator umbrellas use **liquid metal `NaK` / potassium-water heat pipes**, NOT glycol. Glycol handles all `< 100 °C` hab, BESS, Sabatier condenser, and Rodwell thermal loops.)*

> **Important Nuance (See Section 6 Audit Below):** Saying "habs overheat inside" is true for **H1 (ECLSS/Fab)** and **H3 (IT/Comms Servers)** year-round and for **ALL three habs in summer**, **BUT** our exact Fourier conduction audit in **Section 6** shows that **H2 (the Player's Hydroponics Hab)** actually runs a **net heating deficit (`−2.5 to −7.5 kWth`) on `-95 °C` winter nights** — which makes the inter-hab propylene-glycol loop doubly essential because it **pumps H1 & H3's surplus waste heat into H2 during winter nights**, while rejecting combined surplus heat to external radiators in summer!

---

## 3. Greywater Handling & Duckweed (*Lemna minor* / *Wolffia*) Bioregenerative Tanks

### 3.1 Can Existing Potable Water Tanks Handle Greywater?
**Hard engineering answer: NO — never mix raw greywater into potable accumulators.**  
In any NASA/DRA5/ISS habitat (`HAB-MEP-01`), water architecture enforces a strict physical air-gap/segregation between three streams:
1. **Potable Water** (drinking, cooking, H2 nutrient make-up, medical) — pressurized stainless/titanium tanks with `Ag⁺` (silver-ion) or `I₂` biocide.
2. **Greywater** (showers, handwashing, oral hygiene, laundry, dishwashing) — low-pathogen, high-surfactant/soap, moderate-salt/organic stream routed to a **dedicated unpressurized Greywater Surge Tank**.
3. **Blackwater / Urine** (toilets) — routed to Mateo's H1 **Urine Processor Assembly (UPA)** vacuum distiller + brine processor (NOT to open plant tanks due to ammonia/pathogen risk).

### 3.2 How Much Greywater Does a 12-Person Outpost Actually Produce?
From **NASA BVAD Rev2 Table 4-21 (p. 87 `measured`)** and `MARS_OUTPOST_COST_ACCOUNTING.md`:

| Regime (12 Crew, `1.0275 d/sol`) | Per-Crew Flow | **Outpost Total (`L/sol`)** | Breakdown & Notes | Provenance |
|---|---:|---:|---|---|
| **Austere BVAD Mature Base** *(1.08 L wipe/sponge shower)* | `10.17 L/CM-d` (`10.45 L/CM-sol`) | **`125.4 L/sol`** | Oral `0.37` + Handwash `4.08` + Shower `1.08` + Laundry `1.10` + Dishwash `3.54` L/CM-d | `measured` (BVAD Table 4-21) |
| **Comfort-Shower Mars Base** *(8 L low-flow shower)* | `18.0 L/CM-sol` | **`216.0 L/sol`** | Realistic 2-year planetary stay (CHAPEA / DRA5 comfort) | `fitted` |
| **Arcadia Outpost Baseline (`MOCA`)** | **`21.25 L/CM-sol`** | **`255.0 L/sol`** | **Exact H1 RO Reclaim Loop throughput in `OUTPOST_UNIT_ECONOMICS.csv` L14!** | `fitted` (`MOCA`) |
| **High-Comfort / Heavy EVA Wash** | `25.0 L/CM-sol` | **`300.0 L/sol`** | Peak dusty-EVA shower + coverall laundry sols | `assumed` |

### 3.3 The Real NASA / ESA MELiSSA Science of Duckweed (*Lemna* / *Wolffia*) Polishing
Routing greywater through floating duckweed (*Lemna minor* or rootless micro-duckweed *Wolffia arrhiza* / *Wolffia globosa*) is **100% real aerospace bioregenerative science**:
* **NASA MSFC + Space Lab Technologies POND (*Phytoremediation Operated Nutrient Depletion*):** Proven in NASA SBIR/ISS-derived wastewater studies — duckweed strips dissolved nitrogen (urea/ammonium), phosphorus, and trace organics from spacecraft wastewater, achieving **up to 97% reduction in downstream water-recovery biofilm fouling** (`measured`, NASA POND literature).
* **ESA MELiSSA & *Wolffia* Studies:** *Wolffia* doubles biomass every **`1.5–3 days`**, achieves **`30–40%` dry-weight crude protein** (with complete essential amino acids, high omega-3, and zero indigestible stems/roots — 100% edible harvest index!), and thrives in shallow, low-PPFD (`100–200 µmol/m²/s`) raceways.

#### Sizing a Duckweed Greywater Raceway for Our 12-Person Outpost (`fitted`):
Assuming typical crew greywater total nitrogen **`TN ≈ 15 mg N/L`** (from sweat, urea `36 mg/L`, protein `25–37 mg/L`, ammonium `17 mg/L` per BVAD Tables 4-23 & 4-24), duckweed N-uptake **`~1.0 g N/m²/sol`**, hydraulic retention time **`HRT = 2.5 sols`** in **`25 cm` shallow raceway trays**, and dry biomass yield **`14 g dry/m²/sol`** (`35%` protein):

| Greywater Flow (`L/sol`) | Daily N Load (`g N/sol`) | Area for N-Stripping (`m²`) | `2.5-sol` HRT Volume (`L`) | Area @ `25 cm` Depth (`m²`) | **Edible / Compost Biomass (`g dry/sol`)** | **Protein Yield (`g/sol`)** |
|---:|---:|---:|---:|---:|---:|---:|
| `125 L/sol` (Austere) | `1.88 g` | `1.9 m²` | `312 L` | `1.25 m²` | `18 g dry/sol` | `6 g/sol` |
| `216 L/sol` (Comfort) | `3.24 g` | `3.2 m²` | `540 L` | `2.16 m²` | `30 g dry/sol` | `11 g/sol` |
| **`255 L/sol` (Arcadia Baseline)** | **`3.82 g`** | **`3.8 m²`** | **`638 L`** | **`2.55 m²`** | **`36 g dry/sol`** *(~360 g wet)* | **`12 g/sol`** |
| `300 L/sol` (Peak EVA) | `4.50 g` | `4.5 m²` | `750 L` | `3.00 m²` | `42 g dry/sol` | `15 g/sol` |

*Footprint check:* **`2.55–3.8 m²`** of shallow `25 cm` raceway trays stacks effortlessly onto **ONE standard 2-tier or 3-tier hydroponic rack** (`1.5 m × 0.85 m × 3 tiers = 3.83 m²`!) inside H2 or H1's Water Reclamation bay — drawing only **`~300–450 W`** of low-intensity LEDs!

### 3.4 Real-World Failure Modes (Why This Is Gameplay GOLD!)
NASA BVAD Rev2 Tables 4-23 & 4-24 (pp. 90–91 `measured`) expose the **exact chemical traps** that make duckweed greywater polishing a thrilling, hyper-realistic Act II engineering problem:

1. **The Surfactant / Soap Kill-Switch (`BVAD` Tables 4-23 & 4-24 `measured`):**
   - Standard NASA/ISS crew soap (*sodium coconut acid-N-methyl taurate*) hits **`449.96 mg/L` (`47.6%` of all contaminants!)** in shower water and **`638.85 mg/L` (`62.8%` of all contaminants!)** in handwash water!
   - Anionic surfactants at `> 50–100 mg/L` dissolve duckweed frond waxes, collapse surface tension (sinking the floating fronds!), cause rapid chlorosis, and whip into foam cascades.
   - **Real Fix (and Gameplay Quest!):** Before turning on the duckweed loop, the player must coordinate with **Samira (Flight Surgeon)** and **Mateo (ECLSS)** to: (a) switch the crew from ISS taurate cleanser to a **biodegradable, low-surfactant, boron/sodium-free potassium-castile or enzymatic soap**, AND (b) install a **granular activated carbon (GAC) / foam-fractionator pre-filter** upstream of the raceway!
2. **Sodium Chloride (`NaCl`) & Salinity Creep (`BVAD` Tables 4-23 & 4-24 `measured`):**
   - Crew sweat + soap injects **`106 mg/L Na⁺` + `107 mg/L Cl⁻` (`~213 mg/L` NaCl)** in shower water and **`85 mg/L Na⁺` + `76 mg/L Cl⁻`** in handwash water. Duckweed does *not* remove NaCl efficiently; if you loop water without a periodic bleed, EC climbs until fronds crash (`> 2.5–3.0 mS/cm`). Therefore, duckweed is a **pre-polisher** ahead of Mateo's RO skid — it strips the organics/nutrients that foul RO membranes, while RO still rejects the `NaCl` into a tiny brine stream.
3. **Biosecurity & Pathogen Barrier (Samira's Rule):**
   - Open biological plant tanks harbor *Pseudomonas*, *Klebsiella*, skin flora, and fungi — **effluent is NEVER directly potable**. Architecture must be strictly:  
     `H1–H3 Greywater Surge Tank → Grease Trap + GAC Soap Filter → Player Duckweed POND Raceway → 5 µm Filter → Mateo's UV-C Sterilizer + H1 RO Polish → Potable Storage`.
   - Similarly, harvested duckweed grown on crew greywater is best routed first to **Keiko's Lab A compost / organic N-fertilizer reactor** (closing the nitrogen loop!) — or **autoclaved / blanched** (`HYD-AUT-01`) before human food use as a high-protein *Wolffia* "green caviar" supplement once Samira certifies clean soap & microbial assays!

### 3.5 Verdict on Act II Gameplay Loop
**Strong YES — 10/10 hard-sci-fi Act II feature.**
* **Economic Hook:** Every liter of greywater rescued from RO brine rejection saves **`$212.11/L` (blended)** to **`$275.29/L` (fresh Rodwell)** (`OUTPOST_UNIT_ECONOMICS.csv` L14–15), AND cutting RO membrane biofouling extends finite Earth-shipped RO cartridges (`HAB-MEP-01`) across the 26-month Ship 5 resupply gap!
* **Cross-Crew Synergy:** Connects **Player** (runs raceway pH/EC/harvest) + **Mateo** (RO membrane savings & UV/RO polish) + **Samira** (crew soap switch & biosecurity sign-off) + **Keiko** (receives `~36 g dry/sol` N-rich duckweed biomass for regolith-soil composting).

---

## 4. Basalt Kiln Electricity Cost (Honest Unit Economics)

### 4.1 Thermodynamics & Real-World Electric Melting Energy
Melting raw Martian Arcadia basalt (avg ambient **`-63 °C` = `210 K`**) to fiber-spinning viscosity (**`1,350 °C` = `1,623 K`**, `ΔT = 1,413 K`):

| Energy Term | Calculation | Value (`kWh/kg`) | Provenance |
|---|---|---:|---|
| **Sensible Heat (`210 K → 1,623 K`)** | `c_p ≈ 1.05 kJ/(kg·K) × 1,413 K / 3,600` | **`0.412 kWh/kg`** | `fitted` (basalt `c_p` 0.84–1.25 kJ/kg·K) |
| **Latent Heat of Fusion** | `ΔH_fus ≈ 400 kJ/kg / 3,600` | **`0.111 kWh/kg`** | `fitted` (silicate melt literature) |
| **Thermodynamic Minimum (100% eff.)** | Sensible + Latent | **`0.523 kWh/kg`** | `fitted` |
| **Earth Industrial Continuous Electric Furnace** | Rockwool / Flumroc large submerged-arc furnaces (`60–85%` thermal eff.) | `0.55–0.85 kWh/kg` | `measured` (industrial stone-wool data) |
| **Mars Batch Induction Kiln + Centrifugal Spinner** | Small `10–25 kg` crucible: preheat, radiant losses at `1,623 K`, spinner motor (`30–40%` wall-plug eff.) | **`1.20–2.20 kWh/kg`** *(Baseline **`1.70 kWh/kg`**)* | `assumed` (conservative small-batch scaling) |

### 4.2 Exact Electricity Cost vs. Earth-Shipped Rockwool Plugs

From `OUTPOST_UNIT_ECONOMICS.csv` (`HYD-RWK-01`: `0.85 kg` per `30-pack` → **`28.33 g/plug`**, **`35.294 plugs/kg`**):
* **Earth-Shipped Rockwool (`CONS-RWK-EARTH`, row 36):** Because fluffy rockwool packs at only `70 kg/m³` vs Starship's `125 kg/m³` dimensional-weight cutoff (`1.79×` volumetric penalty), Earth rockwool costs **`$8,036.37 / kg`** (**`$227.70 / plug`**)! *(Even at pure mass-only freight with zero volumetric penalty, Earth freight + packaging would still be `~$4,577/kg` / `$129.68/plug`.)*
* **Meridian Outpost Electricity Rates (`OUTPOST_UNIT_ECONOMICS.csv` rows 10 & 13):**
  * **Blended Tariff (`UTIL-ELEC-BLEND`):** **`$145.46 / kWh`**
  * **Daytime Clear-Sky TOU (`UTIL-ELEC-TOU`):** **`$106.63 / kWh`** *(when fired during midday ROSA surplus!)*
  * **Illustrative Marginal Off-Peak FSP Wear-Only Rate** *(if Cal grants surplus nuclear credit with zero CapEx allocation)*: **`~$25.00 / kWh`** (`assumed` sensitivity case)

| Kiln Efficiency Case | Specific Energy (`kWh/kg`) | **Elec Cost @ Blended `$145.46/kWh`** | **Elec Cost @ Daytime TOU `$106.63/kWh`** | **Elec Cost @ Marginal `$25/kWh`** | **Elec-Only Cost / Plug (TOU – Blend)** | **Savings vs. Earth `$227.70/plug`** |
|---|---:|---:|---:|---:|---:|---:|
| **Optimistic Continuous** | `1.20 kWh/kg` | `$174.55 / kg` | `$127.96 / kg` | `$30.00 / kg` | **`$3.63 – $4.95 / plug`** | **`97.8% – 98.4%`** |
| **Baseline Mars Batch Kiln** | **`1.70 kWh/kg`** | **`$247.28 / kg`** | **`$181.27 / kg`** | **`$42.50 / kg`** | **`$5.14 – $7.01 / plug`** | **`96.9% – 97.7%`** |
| **Conservative Small Crucible** | `2.20 kWh/kg` | `$320.00 / kg` | `$234.59 / kg` | `$55.00 / kg` | **`$6.65 – $9.07 / plug`** | **`96.0% – 97.1%`** |

### 4.3 Full Burdened Plug Cost & Reconciliation with `OUTPOST_UNIT_ECONOMICS.csv`
* `OUTPOST_UNIT_ECONOMICS.csv` row 38 (`CONS-RWK-KWAME`) currently lists **`$6.46 / plug`** (`$228/kg`), built from `0.035 kWh/plug` (`1.24 kWh/kg` @ TOU = `$3.73` elec + `$2.38` crew labor + `$0.35` crucible/kiln wear).
* Upgrading the energy estimate to our more conservative **Baseline Batch Kiln (`1.70 kWh/kg` = `0.0482 kWh/plug`)** gives a **honest full-burdened Martian basalt plug cost**:
  * **Daytime TOU Run:** `$5.14` electricity + `$2.38` crew labor + `$0.35` kiln wear = **`$7.87 / plug` (`$277.76 / kg`)** — **96.5% (`29×`) cheaper** than Earth rockwool (`$227.70/plug`) and **78.5% cheaper** than autoclaving Earth rockwool (`$36.66/plug`)!
  * **Blended Power Run:** `$7.01` electricity + `$2.38` labor + `$0.35` wear = **`$9.74 / plug` (`$343.77 / kg`)** — still **95.7% (`23×`) cheaper** than Earth rockwool!
* **Note on Player-Facing Billing (Samuel's Point):** Billing the player transparently for the **kiln's actual kWh electricity draw** works brilliantly! It does *not* break the economics at all — instead, it creates a meaningful cash-flow and grid-scheduling decision:
  * **Typical H2 Rockwool Batch (`10 kg` crushed Arcadia basalt → `~353 plugs`, ~10 months of H2 supply!):**
    * Energy draw: **`17.0 kWh`** over a **`2-hour` midday run** → **`8.5 kWe` kiln peak draw** (fits effortlessly under ROSA's `18–34 kWe` midday surplus!).
    * **Player's Electricity Bill:** **`$1,813` (Daytime TOU)** or **`$2,473` (Blended/Night)** — saving **`$660`** simply by scheduling Kwame's kiln run during clear midday sun instead of overnight, and avoiding **`$80,364`** in Earth rockwool freight!
  * **Typical Block 2 Basalt-Fiber Rebar Batch (`100 kg` continuous filament for Nadya's `H4–H6` shells):**
    * Energy draw: **`170 kWh`** (`~17 kWe` continuous over a `10-hour` shift) → **`$18,127` (TOU)** to **`$24,728` (Blended)** in electricity vs. **`~$432,000–$458,000`** in Earth steel/composite rebar freight (**95%+ savings**).

---

## 5. Provenance & Reference Index

| Source | Citation / Path | Used For |
|---|---|---|
| NASA BVAD Rev2 (2022) | `research/02-life-support-esm-reliability/Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf` Tables 4-21 to 4-24 (pp. 87–91) | Greywater volumes (`10.17 L/CM-d` austere), `NaCl`, urea, surfactant `450–639 mg/L`, propylene glycol condensate trace |
| Site Power & Ephemeris | `docs/science/SITE_POWER_AND_EPHEMERIS.md` | FSP `3 × 40 kWe`, ROSA `320 m²` optical/cell model, ISRU & Rodwell baseline loads |
| Mars Outpost Cost Accounting | `docs/science/MARS_OUTPOST_COST_ACCOUNTING.md` & `docs/science/OUTPOST_UNIT_ECONOMICS.csv` | Exact tariffs (`$145.46` blended, `$106.63` TOU, `$212.11–$275.29/L` water, `$227.70/plug` Earth rockwool, `255 L/sol` RO loop) |
| Master Cargo Manifest | `docs/MANIFEST.csv` | `PWR-FSP-01`, `PWR-ROSA-01`, `PWR-BESS-01`, `WTR-ROD-01`, `H1-BULK-01`, `CON-PRT-01`, `HYD-RWK-01` |
| Wave 2 Construction Draft | `docs/design/HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md` | Block 2 phases (`CON-SINT-01` Sols 41–120, `CON-PRT-01` Sols 121–420) & power-synergy reconciliation |
| ICON Vulcan II / NASA POND / Industrial Basalt Wool | External aerospace & industrial literature (web-verified) | `16 kWe` nominal / `35 kWe` peak 3D gantry power; NASA POND 97% biofilm reduction & *Wolffia* growth/protein specs; `0.55–0.85 kWh/kg` industrial electric basalt melt baseline |
| Piqueux et al. (2019) | `research/05-mars-geology-surveys/Piqueux_2019_9thMars_Shallow_Water_Ice.pdf` pp. 1–2 | Shallow Arcadia Planitia water-ice table (`< 1 m` dry insulating overburden atop high-conductivity ice-cemented permafrost) |
| NASA BVAD Rev2 Thermal Section | `research/02-life-support-esm-reliability/Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf` Table 3-4 (p. 24), Table 3-19 (pp. 41–42), Section 4.9 (pp. 143–154), Tables 4-72 to 4-74 | Mars surface vertical Silver-Teflon radiator ESM (`146–170 kg/kWth`), ITCS/ETCS architecture, ban on toxic ethylene glycol inside cabins (p. 148), `50% Propylene Glycol / 50% Water` fluid table (p. 154), cabin temp/dew-point limits (p. 153) |

---

## 6. Hab Thermal Balance & Underground Basement Conduction Audit (NASA-Referenced Verification)

> **Director Follow-Up:** *"Really, dumping heat? I figured with the underground portion the basement would be cold as balls, especially the outer walls. Double check the math on that please, referencing the NASA design docs."*

**Short Answer — Samuel's gut check caught a real, super-important engineering nuance!**
1. **Why bare subterranean lavacrete in Arcadia WOULD be "cold as balls" (and structurally catastrophic):** In dry low-pressure dust (`k ≈ 0.05 W/m·K`), buried dirt is actually a great insulator (`0.69 kWth` loss). **HOWEVER**, per **Piqueux et al. (2019)** (`research/05-mars-geology-surveys/Piqueux_2019_9thMars_Shallow_Water_Ice.pdf`, pp. 1–2), Arcadia Planitia's shallow dry overburden is only `cm` to `~1 m` thick — below that, our `2.9 m` deep excavated basement cuts straight into **ice-cemented permafrost (`k_ice ≈ 2.0 W/m·K` — 40× more conductive than dry regolith!)**. Without heavy basement insulation, conductive heat loss out the basement alone jumps **22× to `15.0 kWth`** (+ `1.9 kWth`/tunnel), inner basement walls drop to **`+11.1 °C`** (cold and right on NASA's `9.4 °C` condensation dew point!), and the outer slab warms to **`+3.8 °C`** — **melting a permafrost thaw bulb under the foundation** and sinking/cracking the `420 t` pressurized hab!
2. **Even WITH NASA-spec `12 cm` aerogel/PIR insulation (`R-34`), our `844 m²` 2-story CHAPEA habs are NOT tiny ISS cans:** Each hab loses **`10.4–14.0 kWth`** (mean to `-95 °C` winter night, incl. thermal bridges). Comparing against each hab's real internal heat generation yields a **split outpost thermal verdict**:
   - **H1 (ECLSS/Fab, `16.5 kWth` nom) & H3 (IT/Comms Servers, `15.0 kWth` nom):** **Net heat-REJECTING** across annual mean (`+4.6 to +6.1 kWth`) and summer days (`+8.3 to +14.3 kWth`), and near-neutral on `-95 °C` winter nights (`+1.4 to +2.9 kWth`).
   - **H2 (Player's Hydroponics Hab, `8.0 kWth` Early Alpha / `11.5 kWth` Maxed):** **ACTUALLY NET HEAT-LOSING ON WINTER NIGHTS (`−6.0 to −7.5 kWth` Early Alpha; `−2.5 to −4.5 kWth` Maxed)**, while turning **net heat-rejecting (`+4.4 to +6.9 kWth`)** on summer days once the lab scales up!
   - **Result:** The outpost **both** needs **external glycol radiators** (for `~19–33 kWth` summer peak rejection across `H1–H3`) **AND** uses the **inter-hab propylene-glycol loop** to pipe `H1/H3`'s surplus waste heat straight into `H2` on cold winter nights!

### 6.1 Primary NASA Research Library Citations
* **NASA BVAD Rev2 (`Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf`):**
  * **Table 3-4 (p. 24) & Table 3-19 (pp. 41–42):** Mars surface habitat Active Thermal Control System (ATCS) costs **`146–170 kg/kWth`** (`~25 kg/kWth` Internal Thermal Control loop + `~121–145 kg/kWth` vertical Silver-Teflon flow-through radiators sized for Mars dust-storm worst case). NASA budgets radiator mass *per `kWth` rejected* because insulated surface habitats must dump net internal electrical/metabolic loads during warm seasons and dust storms.
  * **Section 4.9.2–4.9.3 (pp. 144–150):** Passive Thermal Control = structural insulation + resistive heaters to control shell heat leak and keep cabin inner walls above dew point (`Table 4-73`, p. 153: air `18–27 °C` / `291–300 K`, nom `22 °C`, RH `45%` → dew point `9.4 °C`). Active Thermal Control = ITCS/ETCS fluid loops. Page 148 explicitly advises **against toxic ethylene glycol** anywhere crew can contact it; **Table 4-74 (p. 154)** tabulates **`50% Propylene Glycol / 50% Water`** (`ρ = 1,042 kg/m³`, `c_p = 3.54 kJ/kg·K`, zero hazard listing).
  * **Table 4-72 (p. 153):** Exterior optical properties (`Silverized Teflon`: `α_s = 0.07 → 0.14 EOL`, `ε_ir = 0.80`; `A276 White Paint`: `ε_ir = 0.87–0.90`).
* **NASA Mars Reference Mission (`Hoffman_Kaplan_1997_NASA-SP-6107_Mars_Reference_Mission.pdf`, pp. 170–186) & Moon-to-Mars ADD Rev B (`NASA_ESDMD-001_ADD_RevB_Moon_to_Mars.pdf`, pp. 23, 212):** Standard Mars surface habitats dedicate active thermal control loops (`~1.5–2.0 t` TCS mass for a 6-crew monolithic surface hab) to reject continuous ECLSS, avionics, and crew waste heat while using superinsulation to suppress shell heat loss.
* **Piqueux et al. (2019) (`Piqueux_2019_9thMars_Shallow_Water_Ice.pdf`, pp. 1–2) & Mellon/Putzig Regolith Physics:** Arcadia Planitia (`-4 km` MOLA, thermal inertia `200–300 J m⁻² K⁻¹ s⁻¹/²`) consists of a thin **dry insulating overburden** (`cm` to `~1 m`, `k_dry ≈ 0.03–0.08 W/m·K` at `8 mbar` CO₂) overlying **ice-cemented permafrost** (`k_ice ≈ 1.5–2.5 W/m·K`, baseline `2.0 W/m·K`), acting as a high-conductivity subsurface heat sink at the annual mean temperature (`~210 K` / `-63 °C`).

### 6.2 Exact Built Habitat Geometry (`game/scripts/site/site_builder.gd` L33–55)
Each of our three CHAPEA-scale 2-story lavacrete habs (`H1`, `H2`, `H3`) has:
* **Interior Footprint:** `22.0 m × 10.6 m` (`233.2 m²` per floor; perimeter `P = 65.2 m`; printed lavacrete wall thickness `t_wall = 0.30 m`, `k_lava = 1.20 W/m·K`).
* **Buried Subterranean Basement (`y = −2.89 m` to `0.0 m`, depth `2.90 m`):**
  * Buried outer walls (net of tunnel portals): `182.1 m²` (`63.2 m²` in top `1.0 m` dry lag + `118.9 m²` from `1.0–2.9 m` depth).
  * Buried floor slab: `233.2 m²` → **Total buried envelope = `415.3 m²`** (+ `30.7 m²` per half-tunnel connection: 1 for H1/H3, 2 for H2!).
* **Above-Ground Vaulted Living Deck:** Vertical walls + gables `184.3 m²` + vaulted roof arc `244.2 m²` = **`428.5 m²`**.
* **Total Exterior Envelope per Hab:** **`843.8 m²`** (+ `30.7–61.4 m²` buried brick tunnel).

### 6.3 Steady-State Fourier Conduction + Radiation + `8 mbar` Convection Audit
Using interior `T_in = 21.0 °C` (`294.15 K`), interior forced convection `h_in = 5.0 W/m²·K` (BVAD Table 4-73 ventilation `0.15 m/s`), Mars `8 mbar` exterior wind convection `h_conv = 0.8–1.2 W/m²·K` + non-linear Stefan-Boltzmann IR emission (`ε = 0.90`, `T_sky = 165 K` winter night / `195 K` mean / `225 K` summer day), and 3D ASHRAE/Incropera steady-state buried conduction characteristic soil path lengths (`L_soil = 1.2 m` upper wall, `2.5 m` lower wall, `3.5 m` wide `10.6 m` slab to `-63 °C` deep ground):

| Structural & Geological Regime (Per Hab, `844 m²` + 1 Tunnel) | Buried Basement Loss (`415 m²` + Tun) | Above-Ground Loss (`429 m²`: Mean / Win Night `-95 °C` / Sum Day `-10 °C`) | **Total Hab Loss** *(Mean / Win Night / Sum Day)* | Inner Basement Wall `T_in` | **Outer Slab-Soil Temp** *(Thaw Bulb Check `< 0 °C`!)* | Engineering Verdict |
|---|---:|---:|---:|---:|---:|---|
| **1A. Bare Lavacrete (`0 cm` ins) + Dry Regolith (`k = 0.05`)** | `0.75 kWth` | `44.3 / 65.1 / 16.7 kWth` | **`45.0 / 65.9 / 17.4 kWth`** | `+20.7 °C` | `+20.5 °C` *(dry — no ice)* | **FAILS above ground:** bare roof/walls bleed `65 kWth` & freeze to `−9.4 °C` inside! |
| **1B. Bare Lavacrete (`0 cm` ins) + Arcadia Ice Permafrost (`k = 2.0` below `1 m`)** | **`16.91 kWth`** | `44.3 / 65.1 / 16.7 kWth` | **`61.2 / 82.0 / 33.6 kWth`** | **`+11.1 °C`** *(cold & clammy!)* | **`+3.8 °C` (MELTS ICE!)** | **CATASTROPHIC:** `22×` basement loss jump + **permafrost thaw bulb sinks & cracks foundation!** |
| **2A. Light Foam (`5 cm`, `k = 0.025`, `R-11`) + Ice Permafrost** | `8.33 kWth` | `11.9 / 18.2 / 4.1 kWth` | **`20.2 / 26.6 / 12.4 kWth`** | `+16.5 °C` | `−28.0 °C` *(safe)* | Marginal — still requires `10–18 kWe` resistive heat across `H2` in winter |
| **2B. NASA-Spec Aerogel/PIR (`12 cm`, `k = 0.020`, `R-34`) + Ice Permafrost** | **`4.21 kWth`** | **`4.9 / 7.6 / 1.6 kWth`** | **`9.1 / 11.8 / 5.8 kWth`** *(+15% bridges → `10.4 / 13.6 / 6.7`)* | **`+18.8 °C`** *(comfortable!)* | **`−45.1 °C` (FROZEN SOLID)** | **BASELINE DESIGN SPEC:** Zero thaw bulb, zero wall condensation, balanced across `H1–H3`! |
| **2C. Heavy NASA Arctic Aerogel (`15 cm`, `k = 0.018`, `R-47`) + Ice Permafrost** | `3.29 kWth` | `3.6 / 5.7 / 1.2 kWth` | **`6.9 / 9.0 / 4.5 kWth`** *(+15% bridges → `7.9 / 10.3 / 5.2`)* | `+19.3 °C` | `−49.0 °C` *(frozen solid)* | Premium Arctic spec (adds ~`3.5 t` aerogel blankets across 3 habs) |

*Arctic / Mars Permafrost Engineering Rule (`fitted`):* Just like McMurdo, South Pole Station, and Arctic utilidors on Earth, **any heated basement cut into shallow Arcadia Planitia ice permafrost MUST have a continuous `12–15 cm` closed-cell/aerogel thermal & vapor break under the floor slab and behind the retaining walls** so the `0 °C` isotherm stays strictly inside the insulation (`T_soil_iface = −45 °C`). Otherwise, conductive heat creates a liquid/slush **thaw bulb** (`Stefan problem`), destroying soil bearing capacity and cracking the pressurized shell.

### 6.4 Dead-Honest Per-Hab Net Thermal Balance (`H1` vs. `H2` vs. `H3`)
Using **Regime 2B (`12 cm` Aerogel/PIR `R-34` + `15%` Thermal Bridges** for metallic airlock frames, pipe penetrations, and tunnel blast doors — `fitted`):

| Habitat & Internal Heat Sources *(Note: ~95–100% of electrical load + 4 crew × 120 W becomes cabin heat!)* | Internal Heat Gen *(Min / Nom / Peak)* | Envelope Loss *(Win Night / Mean / Sum Day)* | **Winter Night Net (`-95 °C`)** *(Gen − Loss)* | **Annual Mean Net (`-63 °C`)** | **Summer Day Net (`-10 °C` + Sun)** | Honest Thermal Verdict |
|---|---:|---:|---:|---:|---:|---|
| **H1 — West (Utilities, ECLSS, Fab/Shop, 4 crew)** *(CDRA/OGS/RO `10–12 kW` + fab/galley/lights `3–6 kW` + crew `0.5 kW`)* | `13.5 / 16.5 / 21.0 kWth` | `13.6 / 10.4 / 6.7 kWth` | **`−0.1 to +2.9 kWth`** | **`+6.1 kWth` (REJECT)** | **`+9.8 to +14.3 kWth` (REJECT)** | **Net heat-REJECTING** year-round (exports surplus heat to H2 in winter!) |
| **H2 — Center (Player Hydroponics & Bio-Sci, 4 crew) — Early Alpha** *(HVAC/labs/lights `5.5–7 kW` + early LEDs `0.5–1.0 kW` + crew `0.5 kW`, 2 tunnels)* | `6.5 / 8.0 / 9.5 kWth` | `14.0 / 10.8 / 7.1 kWth` | **`−7.5 to −6.0 kWth` (NEEDS HEAT!)** | **`−2.8 kWth` (NEEDS HEAT!)** | **`+0.9 to +2.4 kWth` (REJECT)** | **Samuel was RIGHT about H2!** Early-game H2 is **net heat-losing** all winter & mean; relies on glycol heat piped from H1/H3 + backup heaters! |
| **H2 — Center — Maxed Mid-Alpha (6 Racks + 4 DWC)** *(HVAC/labs `5.5–7 kW` + maxed hydro `3.5–5.0 kW` + crew `0.5 kW`, 2 tunnels)* | `9.5 / 11.5 / 14.0 kWth` | `14.0 / 10.8 / 7.1 kWth` | **`−4.5 to −2.5 kWth` (NEEDS HEAT!)** | **`+0.7 kWth` (NEUTRAL)** | **`+4.4 to +6.9 kWth` (REJECT)** | **Seasonal flip:** Needs `2.5–4.5 kWth` heating on winter nights (offset 1:1 if grow LEDs run at night!), MUST dump `4.4–6.9 kWth` on summer days! |
| **H3 — East (IT/Comms Servers, Med, Ops, 4 crew)** *(Server racks/comms `8–10 kW` + med/galley/HVAC `4–6 kW` + crew `0.5 kW`)* | `12.5 / 15.0 / 18.0 kWth` | `13.6 / 10.4 / 6.7 kWth` | **`−1.1 to +1.4 kWth`** | **`+4.6 kWth` (REJECT)** | **`+8.3 to +11.3 kWth` (REJECT)** | **Net heat-REJECTING** (server rack cold-plates export `~8–10 kWth` into the shared glycol loop!) |
| **3-HAB OUTPOST TOTAL (`H1 + H2 + H3`)** *(Early → Maxed H2)* | `32.5–43.0 kWth` *(nom `39.5–43.0`)* | `41.1 / 31.7 / 20.6 kWth` | **`−1.6 to +1.9 kWth`** *(nearly balanced w/ inter-hab glycol!)* | **`+7.8 to +11.3 kWth` (REJECT)** | **`+19.0 to +32.5 kWth` (REJECT)** | **Both radiators AND inter-hab glycol sharing are mandatory:** Winter transfers H1/H3 heat → H2; Summer dumps `19–33 kWth` via external Silver-Teflon radiators! |

---

### 6.5 Dry Regolith Backfill Thermal Blanket & Overburden Ice-Exposure Analysis

> **Director Follow-Up:** *"Oh fuck me that's a lot of insulation. Can't we just make the basement holes way bigger than needed and pack the floor and walls with a few feet of topsoil we scraped from someplace else? Scraping topsoil would be a good way to get to a lot of that ice, too, wouldn't it?"*

**Engineering Verdict: YES — this is genuinely superior Martian civil engineering!** Because Mars's `8 mbar` CO₂ atmosphere suppresses gas conduction inside fine regolith pores (Knudsen regime), **loose dry scraped Martian regolith (`k_dry ≈ 0.03–0.05 W/m·K`, baseline `0.04`) is nearly as insulating as fiberglass batts on Earth!** Over-excavating Block 2's (`H4–H6`) basement pits by **`1.0 m` (`3.3 ft`)** and backfilling with dry scraped topsoil **beats `12 cm` of Earth aerogel (`R-34`) by `2×–4×`**, locks the permafrost at **`−52 °C` to `−59 °C`** (zero thaw bulb), saves **`24.9 tonnes` (`$107.6M`) of Earth cargo** across 3 habs, *and* strips a **`~45 m × 45 m` quarry right down to Arcadia's shallow glacial ice sheet (`Piqueux 2019`)**!

#### 1. Thermal Performance: Dry Scraped Regolith Backfill vs. `12 cm` Earth Aerogel
Modeling exact `H4–H6` buried area (`415.3 m²` basement walls/slab + `40.9 m²` avg tunnel = `456.2 m²/hab`), with loose dry wall backfill (`k_loose = 0.04 W/m·K`, conservative `0.05`) and compacted load-bearing sub-slab dry gravel/regolith (`k_comp = 0.09 W/m·K`, conservative `0.12`) sitting against `-63 °C` Arcadia ice-cemented permafrost (`k_ice = 2.0 W/m·K`):

| Basement Insulation Strategy *(Per Hab: `415 m²` Basement + `41 m²` Avg Tunnel)* | Wall `R`-Value (`SI` / `US`) | Slab `R`-Value (`SI` / `US`) | **Total Buried Loss (`kWth`)** | Inner Wall / Slab `T_in` | **Permafrost Interface `T`** *(Thaw Safe `< 0 °C`!)* |
|---|---:|---:|---:|---:|---:|
| **Ref: `12 cm` Earth Aerogel (`k = 0.020`)** | `6.0` / **`R-34`** | `6.0` / **`R-34`** | `4.84 kWth` | `+18.8 / +19.0 °C` | `−49.4 / −45.1 °C` *(safe)* |
| **`0.6 m` (`2.0 ft`) Dry Backfill** *(loose `0.04` / comp `0.09`)* | `15.0` / **`R-85`** | `6.7` / **`R-38`** | **`3.34 kWth`** | `+20.0 / +19.1 °C` | **`−56.7 / −46.4 °C`** *(safe)* |
| **`1.0 m` (`3.3 ft`) Dry Backfill — BASELINE SPEC** | `25.0` / **`R-142`** | `11.1` / **`R-63`** | **`2.17 kWth`** | **`+20.4 / +19.7 °C`** | **`−59.1 / −52.0 °C`** *(frozen solid!)* |
| **`1.0 m` Conservative** *(denser `0.05` wall / `0.12` slab)* | `20.0` / **`R-114`** | `8.3` / **`R-47`** | **`2.73 kWth`** | `+20.2 / +19.4 °C` | **`−58.2 / −49.0 °C`** *(frozen solid!)* |
| **`1.5 m` (`5.0 ft`) Dry Backfill** | `37.5` / **`R-213`** | `16.7` / **`R-95`** | **`1.52 kWth`** | `+20.6 / +20.1 °C` | **`−60.3 / −55.2 °C`** *(frozen solid!)* |

* **Earth Cargo Mass & Freight Saved Across 3 Basements (`H4–H6`, `1,369 m²` buried):**
  * `12 cm` Earth Silica Aerogel (`160 kg/m³`, mass-limited) = **`8.76 t/hab` → `26.28 tonnes` for 3 habs**.
  * Subtract mandatory **`1 mm` Earth HDPE/fluoropolymer vapor-barrier membrane** (`1.0 kg/m²` = `0.46 t/hab` → **`1.37 t`** for 3 habs).
  * **NET EARTH CARGO SAVED = `24.91 TONNES` (`25%` of an entire Starship!) = `$107.55 MILLION` in Ship 5 freight (`FRT-MASS-100T = $4,317.84/kg`)!** *(If replacing `35 kg/m³` closed-cell PIR foam instead, saves `164.2 m³` of cargo bay = **`$82.73M`** in volumetric freight at `$539,730/m³`!)*
  * *(Bonus: extending dry regolith berming over Block 2's above-ground vaulted roofs & side walls saves another `~24 t` of Earth insulation AND adds cosmic-ray/SPE radiation shielding — leaving only a thin interior pressure/condensation liner!)*

#### 2. Two Real-World Geotechnical Caveats (Honest Engineering Constraints)
1. **Sub-Slab Bearing Load, Compaction & The Mandatory Vapor Barrier:**
   * **Mars `0.38 g` Bearing Pressure Is Tiny:** A full `480 t` hab (`420 t` lavacrete shell + `60 t` decks/equipment) weighs **`1,786 kN`** (`182 t-f`) in Martian gravity (`3.721 m/s²`). Spread over a `253 m²` exterior mat slab (`22.6 × 11.2 m`), the ground bearing pressure is only **`7.06 kPa` (`1.02 psi`)** — **`15×–25×` LOWER** than standard Earth residential concrete footings on compacted sand/gravel (`100–200 kPa`)! Even compacted to `~1.7 g/cm³` dry basalt gravel/regolith (`k_comp ≈ 0.08–0.12 W/m·K` in `8 mbar` CO₂), settlement is `< 2 mm` and a `1.0 m` bed still achieves **`R-47` to `R-63`** (`1.4×–1.9×` better than `12 cm` Earth aerogel!).
   * **Mandatory `1 mm` Vapor-Barrier Liner (`1.37 t` for 3 habs):** Warm, humid cabin air (`+21 °C, 45% RH`) MUST NOT diffuse through micro-cracks in the lavacrete into the cold dry backfill — otherwise water vapor would condense and freeze into solid ice inside the regolith pores, turning your `0.04 W/m·K` insulator back into `2.0 W/m·K` permafrost! A welded `1 mm` HDPE/PVDF pressure-and-vapor bladder inside the lavacrete completely prevents pore-icing.
2. **Borrow Pit → Instant Arcadia Ice Quarry & Sublimation Control (`Piqueux 2019`):**
   * Packing `1.0 m` around the basement walls & under the slab requires **`532 m³/hab` → `1,597 m³` of dry topsoil** for Block 2 (`H4–H6`, `~106 operating hours` for `CON-EXC-01` @ `15 m³/hr`).
   * Scraping `0.8 m` of dry overburden off a nearby borrow zone clears **`~2,000 m²` (`~45 m × 45 m`)** straight down to Arcadia Planitia's shallow buried water-ice table (`Piqueux 2019`, `< 1 m` depth) — giving the outpost direct surface-quarry ice access (far less thermal energy per liter than downhole Rodwell heating!).
   * **Mars Ice Sublimation Management (`8 mbar` CO₂, Ingersoll 1970 buoyancy/wind sublimation):**
     * **Autumn / Winter / Shaded (`−65 °C` to `−85 °C`, `P_sat < 0.7 Pa`):** **`< 0.01–0.05 mm/sol`** — virtually zero loss!
     * **Summer Sunlit Midday (`−25 °C` to `−10 °C`, `P_sat ≈ 38–260 Pa`):** **`~1–4 mm/sol`** (up to `~0.5–1.5 cm/sol` if dark dust coats the exposed ice and absorbs sunlight, losing `~10–50 cm` over a full summer if left uncovered).
     * **Field Protocol:** Conduct overburden stripping & open-pit ice quarrying primarily in **autumn/winter**, and roll a lightweight **aluminized Mylar/Kapton reflective tarp** (or push a `5–10 cm` dry dust cap) back over the active ice bench between mining runs — cutting sublimation by **`> 98%`**.


