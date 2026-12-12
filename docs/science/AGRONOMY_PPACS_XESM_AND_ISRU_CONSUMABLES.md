# Agronomy Architecture, PPACS Soil Selection, Zero-Magic Payback Engineering & ISRU Consumables Specification

> **Status:** Engineering & Agronomy Science Reference Specification (Arcadia Planitia 12-Crew Outpost)  
> **Scope:** Aligns directly with [`SITE_POWER_AND_EPHEMERIS.md`](SITE_POWER_AND_EPHEMERIS.md) — Central-Eastern Arcadia Planitia (`39.8° N, 202.1° E, −4.0 km MOLA`, `0.6 m` dry sandy overburden over buried ice, `12 crew`, `3 × 40 kWe` buried/bermed FSP @ `150 m` standoff, `760-sol` / 26-month Alpha resupply window).  
> **Provenance Discipline:** Every quantitative parameter is tagged per [`docs/PROVENANCE.md`](../PROVENANCE.md) as `measured`, `fitted`, `assumed`, or `placeholder`, anchored to the repository's local `research/` library and verified COTS/NASA hardware specifications.

---

## 1. Executive Summary for Watney Protocol

This reference answers four foundational engineering questions for the Arcadia Planitia agronomy lab using **Extended Equivalent System Mass (xESM)** (`Ho_2022_npjMicrogravity_Extension_of_ESM_Mars.pdf`, *npj Microgravity* 8:30), **NASA BVAD Rev. 2** (`Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf`), and the **PPACS global Martian soil taxonomy** (McBratney et al., 2026, *Catena* 275:110649):

1. **Why Arcadia Planitia Runs Hydroponics First (and What PPACS Says About Our Dirt):**
   - Arcadia Planitia (`−4.0 km` MOLA, sandy `200–300 TI` plains over shallow ice) sits in the PPACS northern-lowland coarse realms (**`Gareth`/`Hareth`/`Kareth`/`Mareth`**, with transitional **`Fareth`** margins).
   - **Pure Water-Culture Hydroponics (NFT/DWC)** is soil-invariant at fixed site (`0.23%` overburden spread) and wins **`100.0%` of 2,000 symmetric Monte Carlo trials** over both local-aggregate hydroponics (`Mareth` optimal feedstock) and perchlorate-free untreated regolith (`Fareth` optimal silt loam).
   - **Untreated Surface Regolith Fails Everywhere on Mars:** Phoenix WCL (`Hecht_2009_LPSC_Perchlorate_Martian_Soil.pdf`) and Defined Mars Media (`Greene_Nattermann_2026`, `~2.89 mM ClO₄⁻` = `0.5–0.7 wt%`) exceed human thyroid food-safety thresholds (`~50 ppm`) by `>1,000×` and suppress crop yields by `>95%`. Even if a clean `< 50 ppm` deposit is excavated/remediated, soil physics (Saxton & Rawls 2006 + Cosby 1984) overturns PPACS's 72%-clay `Nohibareth` (`41.5%` bed volume trapped as unusable dead water + root hypoxia!) in favor of Silt-Loam **`Fareth`** (`93.6%` MC wins).
2. **Compressing Break-Even from `25.2 Years` Down to `2.69 Years` (`955 Sols`) — Without Magic Physics:**
   - Conservative BVAD defaults give a brutal **`25.2 yr` (`8,944 sol`)** break-even at 12-crew scale.
   - Using six explicit, COTS-grounded engineering mechanisms—with **zero magic reactor waste-heat piping** (proven worse than a night curtain + 500 V DC electric even at `150 m`!) and an **11-crop anti-mutiny "Watney Bistro" menu**—compresses break-even to **`2.69 Earth years` (`955 sols`, ~1.25 synodic cycles)** in a **100% dust-storm-proof opaque hypobaric bay** (`2.50 yr` with clear-sky daylight hybrid).
3. **xESM-Ranked In-Situ Consumables (What to Make vs. Design Out vs. Always Import):**
   - **Make/Design Out Day 1 (`4–121 sols` payback):** RodWell ice water (`6 sols`), Mars-air $\text{CO}_2$ (`4 sols`), **reusable autoclavable silicone clone collars** (`25 sols` — beats `1,450°C` ISRU basalt rockwool by `15×` faster payback & `2.3×` higher xESM savings!), inline UV-C LED + ozone disinfection (`121 sols`).
   - **Close for Multi-Mission (`310–443 sols` payback):** On-site seed/tuber bank (`310 sols`), Mars-air gliding-arc plasma $\text{HNO}_3$ (`349 sols`), and biological urine nitrification + stalk mineralization (`443 sols`).
   - **NEVER Make In-Situ (Always Import):** K, P, Ca, Mg, and Fe from raw regolith leaching (`-329` to `-1,710 kg` xESM *loss* due to toxic perchlorate & heavy-metal scrubbing vs. importing just `~44 kg` of pure dry $\text{KH}_2\text{PO}_4/\text{K}_2\text{SO}_4$ per 760 sols!).

---

## 2. PPACS Soil Physics Audit at Arcadia Planitia vs. Global Mars Realms

| PPACS Areth | Surface (%) | USDA Texture (`fitted`) | Clay / Sand / Silt (%) (`measured`) | Gravel (%) (`measured`) | pH (`measured`) | S&R AWC (mm/m) (`fitted`) | Cosby AWC (mm/m) (`fitted`) | S&R / Cosby AFP (`fitted`) | Optimal Engineering Role (`fitted`) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| **`Nohibareth`*** *(PPACS #1)* | — | Heavy Clay | 72.0 / 0.0 / 28.0 | 0.00 | 6.80 | **92.7** *(PPACS: 202)* | **102.3** | 0.104 / **0.039** | **Avoid** (dead-water trap `415 L/m³`, hypoxia, `+5 km` EDL risk) |
| **`Bareth`** | 11.86 | Heavy Clay | 72.3 / 2.0 / 25.7 | 0.00 | 7.15 | **94.2** | **101.1** | **0.097** / **0.040** | **Avoid** (same clay hypoxia + scarce volcanic highland ice) |
| **`Fareth`** | 10.03 | **Silt Loam** | 4.6 / 41.6 / 53.8 | 0.58 | **7.29** | **144.2** | **122.9** | **0.196** / **0.252** | **#1 Untreated Regolith** *(conditional `< 50 ppm` $\text{ClO}_4^-$; `93.6%` MC wins)* |
| **`Dareth`** | 9.78 | **Silt Loam** | 9.2 / 30.1 / 60.6 | 0.30 | 7.58 | **165.9** | **140.7** | 0.150 / 0.213 | **#2 Untreated Regolith** *(`6.4%` MC wins)* |
| **`Careth`** | 7.85 | **Silt Loam** | 8.7 / 30.5 / 60.8 | 0.27 | 7.78 | **165.8** | **140.0** | 0.152 / 0.217 | **#3 Untreated Regolith** |
| **`Gareth`** *(Arcadia analog)* | 15.16 | Sandy Loam | 1.3 / 55.7 / 43.0 | 1.28 | 8.00 | 112.1 | 98.1 | 0.255 / 0.283 | **Optimal Pure Hydroponics Site** *(thinnest `6.68 m` overburden, `-3 to -4 km` EDL, shallow ice)* |
| **`Lareth`** | 6.18 | Loamy Sand | 0.2 / 78.6 / 21.2 | 6.15 | 7.98 | 51.1 | 69.8 | 0.331 / 0.283 | **#2 Washed Aggregate Hydroponics** (`0.2%` clay) |
| **`Mareth`** *(Arcadia cobbles)* | 14.47 | Gravelly Sand | 0.03 / 91.0 / 9.0 | 16.71 | 8.20 | 23.4 | 54.9 | 0.349 / 0.260 | **#1 Washed Aggregate Hydroponics** (`100%` MC wins) & **lavacrete feedstock**; **Worst** for regolith farming |

> **Design Tie-In to Watney Protocol:** Arcadia Planitia's sandy basaltic plain (`Gareth`/`Mareth` analog, `−4.0 km` MOLA, `0.6 m` overburden over clean ice) is **ideal for Pure Hydroponics (H2 Lab) + lavacrete/aggregate construction**, while explaining exactly why **Lab A & Lab B must bioremediate/wash perchlorate and amend pH/organics** before any local soil trial can rival hydroponics.

---

## 3. Anti-Mutiny Diet Engineering: The 11-Crop "Watney Bistro" Menu

Boiling potatoes plus multivitamins for 760 sols creates an acute psychosocial risk ("a long walk with a short air supply"). Yet trying to close 100% of dietary fats and proteins via crops (`BVAD` Table 4-92 "All ELS Crops", `65.3 m²/CM`) dedicates **`71%` of the farm (`46.4 m²/CM`) solely to low-yield Soybeans (`4.54 g dw/m²/d`)**.

**The Engineering Sweet Spot:** Grow **11 high-morale carbohydrate, legume, fresh-salad, fruit, and aromatic crops** locally (`25%` of crew calories + `~789 g/CM-sol` = **`1.74 lb/person/day`** of fresh produce, bread, and potatoes!), while importing compact, water-free **culinary fats/oils (`9.0 kcal/g` — 2.3× the energy density of carbs!)**, shelf-stable lean proteins/cheeses, spices, and multivitamins.

### Table 3.1 — Watney Bistro 11-Crop Portfolio (`measured` from `Ewert_2022_BVAD.pdf` Table 4-90 p. 173 & Table 4-89 p. 172)

| Crop (Recommended Space Cultivar) | Area Share (%) | Edible Dry Yield (`g dw/m²·d`) (`measured`) | Fresh Yield (`g fw/m²·d`) (`measured`) | Harvest Index (`measured`) | Canopy Height (`m`) (`measured`) | DLI (`mol/m²·d`) (`fitted`) | Crew Meal & Morale Role |
|---|---:|---:|---:|---:|---:|---:|---|
| **White Potato** *(Norland / Yukon Gold)* | 30% | 21.06 | 105.3 | 70% | 0.65 | 31 | Roast potatoes, mash, hashbrowns, gnocchi |
| **Sweet Potato** *(TU-82-155)* | 22% | 24.70 | 51.7 | 60% | 0.65 | 34 | Sweet potato wedges, curry base, pies, β-carotene |
| **Dwarf Wheat** *(USU-Apogee)* | 20% | 20.00 | 22.7 | 40% | 0.50 | 58 | Fresh sourdough bread, tortillas, fresh pasta |
| **Dry Bean** *(Dwarf Bush Pinto/Black)* | 6% | 10.00 | 11.1 | 40% | 0.50 | 30 | Chili, refried beans, hummus, plant protein |
| **Snap / Garden Pea** *(Little Marvel)* | 4% | 10.73 | 12.2 | 40% | 0.50 | 28 | Sweet peas, stir-fry crunch, fresh pods |
| **Dwarf Cherry Tomato** *(Red Robin)* | 6% | 10.43 | 173.8 | 45% | 0.40 | 30 | Fresh marinara, pico de gallo, snacking |
| **Bell & Chili Pepper** *(Española Improved — ISS flown)* | 4% | 10.43 | 148.9 | 45% | 0.40 | 28 | Capsaicin heat (vital in microgravity/hab!), Vitamin C |
| **Green Onion / Scallion** *(White Lisbon)* | 2% | 9.00 | 81.8 | 90% | 0.25 | 20 | Savory aromatic foundation of every cooked dish |
| **Carrot** *(Thumbelina / Nantes)* | 2% | 8.98 | 74.8 | 60% | 0.25 | 25 | Roast root veg, crunch, soups |
| **Strawberry** *(Seascape / Albion)* | 2% | 7.79 | 77.9 | 35% | 0.25 | 24 | Fresh dessert fruit — unmatched crew morale ROI |
| **Lettuce, Spinach & Herbs** *(Outredgeous + Basil/Chives/Cilantro)* | 2% | 6.57 | 131.4 | 90% | 0.25 | 17 | Daily crisp salads + fresh culinary herbs |
| **Composite Watney Bistro (11 spp.)** | **100%** | **18.47** | **72.4** | **54.2%** | **0.55** | **35.9** | **`10.9 m²/CM` (`131 m²` for 12 crew @ 25% kcal) → `789 g/CM-sol` fresh!** |

**Menu Comparison (`fitted` at `3.2 µmol/J` liquid-cooled LEDs):**
- **Spartan Potato-Only (2 spp.):** `8.87 m²/CM` (`84.5 kcal/m²·sol`) — cheapest by `2.0 m²/CM`, severe mutiny risk.
- **Watney Bistro (11 spp. + imported oils/spices):** **`10.90 m²/CM`** (`68.8 kcal/m²·sol`, `0.148 kW/m²` LED) — **only `+2.0 m²/CM` (`+23%`) for 11 culinary crops & `789 g/day` fresh produce!**
- **BVAD Oilseed-Closed (Soybean + Peanut):** **`25.69 m²/CM`** (`29.2 kcal/m²·sol`) — **`2.36×` larger** purely from trying to grow cooking oil in hydroponics!

---

## 4. Exact Engineering Mechanisms: How Payback Drops from 25.2 Years → 2.69 Years (With Existing Products)

In the conservative BVAD baseline (`Ewert_2022_BVAD.pdf` Table 3-4), 12-crew Pure Hydroponics takes **`8,944 sols` (`25.2 yr`)** to break even against prepackaged Earth food. Below is **EXACTLY** how each efficiency gain is physically achieved, the verified COTS/NASA product proving it exists today, and its quantitative contribution:

### Mechanism 1 — Plug Recurring Operating Leaks (`25.2 yr → 11.0 yr` at 12-crew scale)
In the conservative baseline, `65%` of daily food mass saved (`2.24 kg/sol` at 4 crew; `6.72 kg/sol` at 12 crew) leaked right back out as recurring labor, disposable plugs, single-pass fertilizer salts, and whole-frame spares. Fixing all four (honestly charging **`+320 kg` xESM capital** at 12 crew for the hardware):
1. **Design Out Disposable Plugs (`-100%` plug resupply):** Replace single-use Grodan rockwool/Oasis foam cubes with **autoclavable medical-grade silicone clone collars** snapped into 316L stainless-steel mesh net baskets, steam-sterilized in H2's existing lab autoclave between harvests.
   - *Existing Products:* Commercial autoclavable silicone cloning collars & aeroponic/NFT inserts (e.g., [Clone King / EZ-Clone Collar Architectures](https://www.ezclone.com/), [CropKing NFT Food-Grade Channels](https://www.cropking.com/)).
2. **Close 80% of the NPK Mineral Loop via Urine Nitrification + Stalk Digestion (`-80%` salt import):** Route source-separated crew urine through an aerated biological nitrification reactor (AOB/NOB bacteria convert volatile $\text{NH}_4^+$ into odor-free, plant-ready $\text{NO}_3^-$ over 5–10 days), polish trace pharmaceuticals via Granular Activated Carbon (GAC), pasteurize via vacuum distillation (recovering pure water), and mineralize inedible potato/wheat stalks (`Strayer et al. 2002`, `BVAD` p. 177: `>50%` crop-residue mineral recovery).
   - *Existing Product:* **VunaNexus / Eawag Aurin Reactor** ([vunanexus.com](https://www.vunanexus.com/) | [Eawag VUNA Project](https://www.eawag.ch/en/department/eng/projects/vuna/)) — commercially deployed, certified urine-to-liquid-fertilizer plant.
3. **Automate Dosing, Imaging & Routine Tending (`-80%` crew labor, cutting `CT` from `0.54` to `0.11 kg/sol` @ 4 crew):** Replace daily manual pH/EC hand-dosing and inspection with continuous closed-loop industrial probes, multi-channel peristaltic dosers, and rail-mounted multispectral camera health diagnostics (detecting chlorosis/wilting 3–5 days before human eyes).
   - *Existing Products:* **Bluelab Pro Controller + PeriPod Peristaltic Dosers** ([bluelab.com](https://bluelab.com/)), **Atlas Scientific Industrial EZO pH/EC/DO Embedded Circuits** ([atlas-scientific.com](https://atlas-scientific.com/)).
4. **Active-Only Spares Accounting (`14%/yr` → `5%/yr` blended):** Separate wear components (pumps, peristaltic tubing, pH probes, LED drivers = `~30%` of rack mass @ `15%/yr`) from static aluminum/stainless frames and polymer gullies (`~70%` @ `1%/yr`).

### Mechanism 2 — Palatable 11-Crop Menu + High-Efficacy Liquid-Cooled LEDs (`11.0 yr → 8.7 yr`)
- Switching from conservative `15 g/m²/sol` mixed crops (`0.18 kW/m²`, older `2.2–2.8 µmol/J` air-cooled LEDs) to the **Watney Bistro 11-crop portfolio (`18.47 g dw/m²/sol`)** under **modern commercial liquid-cooled horticultural LEDs (`3.2–3.6 µmol/J` PPE)** trims growing area by `19%` and cuts LED electrical load to `0.148–0.165 kW/m²` while simultaneously extracting `80–100%` of fixture heat into a closed fluid loop before it enters cabin air.
- *Existing Products:* **Agnetix PHENOM / ZENITH Liquid-Cooled Vertical-Farm LEDs** (`up to 3.61 µmol/J`, hydronic heat capture; [agnetix.com](https://agnetix.com/)), **Oreon Water-Cooled LED Top-Lights** (`up to 4.1–4.2 µmol/J`; [oreon-led.com](https://www.oreon-led.com/)).

### Mechanism 3 — Move Plants Out of Human Habitats Into Hypobaric Unshielded Bays + `60°C` Radiators (`8.7 yr → 3.7 yr`)
- **Hypobaric Unshielded Plant Structure (`V_eq`: `79.3 → 13.4 kg/m³`):** NASA's *own* **BVAD Rev. 2 Table 3-4 (p. 24)** specifies Mars Surface **Unshielded Inflatable Volume = `9.16 kg/m³` nominal, `13.40 kg/m³` upper** (vs. `170 kg/m³` human-shielded!). Plants thrive at `25–50 kPa` hypobaric pressure (Wheeler / NASA KSC) with zero cosmic-ray shielding and only thin `50 mm` silica aerogel exterior insulation (`k = 0.014 W/m·K`, `U = 0.25 W/m²·K`). Humans only enter via brief EVA/shirt-sleeve pressurization or tend remotely via rail gantry!
  - *Existing Products:* **Aspen Aerogels Spaceloft® (`0.014 W/m·K`) / Pyrogel® XTE** ([aerogel.com](https://www.aerogel.com/)), **Vector Foiltec Texlon® Multi-Layer ETFE Pneumatic Cushions** ([vector-foiltec.com](https://www.vector-foiltec.com/)).
- **High-Temperature (`60°C`) Direct LED Liquid Radiators (`C_eq`: `146 → 45 kg/kWth`):** BVAD's `146 kg/kWth` assumes rejecting low-grade `20°C` crew-cabin heat through chilled-water loops. Because Agnetix/Oreon LED cold-plates can safely circulate `55–65°C` silicone/glycol fluid directly to an exterior Mars radiator facing `-40°C` to `-65°C` Mars sky/air, driving temperature difference $\Delta T$ jumps from `~20 K` to **`~100 K`**! By Stefan–Boltzmann ($q \propto \varepsilon\sigma(T_{\text{rad}}^4 - T_{\text{sink}}^4)$), radiator area and mass drop by **`>3×`** (`C_eq ≈ 45 kg/kWth`, matching BVAD's own lower bound in Table 3-4!).

### Mechanism 4 — Buried FSP Power (`54 kg/kW`), Compact Multi-Tier Racks (`0.80 m³/m²`), & Bioregenerative ECLSS Credit (`3.7 yr → 2.69 yr` / `955 sols`)
- **Buried/Bermed FSP (`54 kg/kWe`):** Directly matches **`Ewert_2022_BVAD.pdf` Table 3-4 (p. 24)** Mars Surface nuclear lower bound (`54 kg/kWe`) AND **`SITE_POWER_AND_EPHEMERIS.md` §2.3** (our `3 × 40 kWe` pit-emplaced, 2.5 m regolith-bermed reactors eliminate heavy onboard metallic shadow shields!).
- **Compact Multi-Tier Dwarf Racks (`0.80 m³/m²`):** Stacking short `0.25–0.65 m` dwarf cultivars (Table 3.1) 2–3 tiers high inside automated-aisle racks (`Wheeler_2024_Frontiers_Vertical_Farming_Efficiency.pdf`) cuts volumetric overhead by `30%`.
- **Bioregenerative $\text{O}_2/\text{CO}_2/\text{H}_2\text{O}$ ECLSS Credit (`0.55 kg ESM / kg dry edible`):** At 12-crew scale (`1.86 kg/sol` dry edible → `3.43 kg/sol` total dry biomass), photosynthesis scrubs **`5.0 kg/sol CO₂`**, generates **`3.7 kg/sol` breathable $\text{O}_2$** (`~37%` of 12-crew metabolic $\text{O}_2$!), and biologically distills **`~450 L/sol`** of transpired water—offsetting CDRA/OGA/WRS consumables and spares.

### Mechanism 5 — No-Magic Thermal Audit: Why We Do NOT Pipe Nuclear Reactor Waste Heat Across Mars!
Before proposing "piping free waste heat from the FSP reactors to warm a transparent greenhouse," we ran the literal cylindrical radial conduction + Darcy–Weisbach pumping physics (`40 mm` ID insulated twin pipe, `40 mm` Aspen Pyrogel XTE `k = 0.018 W/m·K`, `85°C` supply / `65°C` return in `-65°C` Mars soil, delivering `15 kWth`):

| Reactor Standoff Distance | Transit Heat Loss (`fitted`) | Twin Pipe + Fluid + Aerogel Mass (`fitted`) | **Hot-Pipe Loop xESM** | **500 V DC Electric Heater Only** | **Retractable Night Curtain + 500 V DC** | Engineering Verdict |
|---:|---:|---:|---:|---:|---:|---|
| **`150 m`** *(Watney bermed FSP)* | `4.65 kW` (**23.7%**) | `1,439 kg` | **1,545 kg** | `1,342 kg` | **`444 kg`** | **Curtain + Electric wins by `3.5×`!** |
| `300 m` | `9.30 kW` (38.3%) | `2,784 kg` | 2,990 kg | 1,369 kg | **`453 kg`** | Curtain + Electric wins by `6.6×` |
| `500 m` | `15.50 kW` (50.8%) | `4,576 kg` | 4,922 kg | 1,405 kg | **`465 kg`** | Curtain + Electric wins by `10.6×` |
| **`1,000 m`** *(DRA 5.0 unbermed)* | `31.00 kW` (**67.4%**) | `9,058 kg` | **9,804 kg** | `1,495 kg` | **`495 kg`** | **Curtain + Electric wins by `19.8×`!** |
| `5,000 m` | `155.0 kW` (91.2%) | `44,908 kg` | 70,173 kg | `2,215 kg` | **`735 kg`** | Pure fantasy (`253 kW` pump power!) |

> **Zero-Piping Thermal Architecture for Arcadia Planitia:**
> 1. **Do NOT run hot thermal pipes from FSP-1/2/3 to H2.** Even at `150 m`, piping loses `23.7%` of heat and weighs `3.5×` more than simply keeping a compact insulated bay!
> 2. **Opaque Aerogel-Insulated Hypobaric Bay + Out-of-Phase Lighting Bays (`S4`, `2.69 yr` payback):** At `39.8° N` Arcadia Planitia (`10°` north of DRA 5.0's solar limit, where winter dust storms cut daylight by `99%`), splitting the `131 m²` farm into two staggered bays (**Bay A lit `00:00–16:00`**, **Bay B lit `12:00–04:00`**) uses Bay A's `60°C` liquid-cooled LED reject heat to warm Bay B across **`0 m` of internal plumbing**—achieving `100%` dust-storm immunity and virtually matching a transparent ETFE daylight dome (`2.69 yr` vs `2.50 yr`, only `65 sols` difference!).
> 3. If a transparent ETFE skylight/viewing cupola is added for crew psychology, pair it with an automated **Ludvig Svensson aluminized infrared night curtain** ([ludvigsvensson.com](https://www.ludvigsvensson.com/)) backed by `10 mm` Aspen Spaceloft to slash night heat loss `-72%`.

---

## 5. xESM-Optimized In-Situ Consumables Priority Ladder (12-Crew, 760-Sol Alpha Window)

Every recurring greenhouse consumable was evaluated through the identical Ho et al. (2022) xESM model (`hardware + pressurized volume + power + First-Law cooling + spares + crew time` vs. Earth import mass + stowage volume):

| Rank & Consumable | Strategy | Earth Mass Saved / 760 Sols | ISRU/Reuse Capital xESM | **Payback (12 Crew)** | **Net 760-Sol xESM Savings** | COTS / NASA Hardware Reference |
|---|---|---:|---:|---:|---:|---|
| **1. Water ($\text{H}_2\text{O}$)** | **ISRU:** Arcadia `0.6 m` Ice RodWell | `22,466 kg` | `208 kg` | **6 sols** | **`+24,910 kg`** | Honeybee Robotics RedWater RodWell (`TRL 5–6`) |
| **2. $\text{CO}_2$ Enrichment (`1,200 ppm`)** | **ISRU:** Mars Air HEPA + Micro-Blower | `5,951 kg` | `35 kg` | **4 sols** | **`+7,052 kg`** | Sabatier Intake Tap (`BVAD` Table 4-85) |
| **3. Seedling Plugs** | **DESIGN OUT:** Autoclavable Silicone Collars + 316L Net Cups | `489 kg` | `31 kg` | **25 sols** | **`+923 kg`** | Autoclavable Medical Silicone Clone Collars ([ezclone.com](https://www.ezclone.com/)) |
| **4. Loop Sanitizers (Biofilm)** | **ISRU:** Inline UV-C LED + Micro-Ozonator | `178 kg` | `32 kg` | **121 sols** | **`+166 kg`** | **AquiSense PearlAqua UV-C LED** ([aquisense.com](https://www.aquisense.com/)) + Ozotech Corona Ozonator |
| **5. Seeds & Seed-Tubers** | **BIO-REUSE:** Desiccated Cold Seed Bank | `19 kg` | `8 kg` | **310 sols** | **`+12 kg`** | Open-pollinated NASA cultivars (`Apogee`, `Red Robin`, `Norland`) |
| **6. Nitric Acid ($\text{HNO}_3$ pH-Down + N)** | **ISRU:** Mars-Air Gliding-Arc Plasma (`50 kWh/kg N`) | `192 kg` | `88 kg` | **349 sols** | **`+104 kg`** | **N2 Applied Modular Plasma N-Fixer** ([n2applied.com](https://n2applied.com/)) |
| **7. Bulk NPK Salts (`80%` Closure)** | **BIO-LOOP:** Urine Nitrification + Stalk Digester | `455 kg` | `249 kg` | **443 sols** | **`+179 kg`** *(`+1,670 kg` @ 2k sols)* | **VunaNexus / Eawag Aurin** ([vunanexus.com](https://www.vunanexus.com/)) + ESA MELiSSA |
| **8. Seedling Plugs (Alt.)** | *ISRU: `1,450°C` Melt-Spun Basalt Rockwool* | `489 kg` | `417 kg` | *386 sols* | *`+403 kg` (beaten by #3!)* | Industrial basalt spinner — **do not build solely for plugs** (`15×` slower payback than silicone collars + respirable silica fiber hazard; only viable at >100-crew industrial colony making hab insulation!) |
| **9. Secondary Basalt Minerals (Ca/Mg/Fe)** | *ISRU: Acid-Leaching Washed Basalt* | `114 kg` | `328 kg` | **Never** | **`−329 kg` (LOSS)** | **DO NOT MAKE — IMPORT!** Acid-leaching basalt mobilizes toxic Al, Cr, Ni (`Greene_Nattermann_2026`). |
| **10. K & P Salts ($\text{KH}_2\text{PO}_4$/$\text{K}_2\text{SO}_4$)** | *ISRU: Raw Regolith Aqueous Leaching* | `44 kg` *(post-80% loop)* | `1,474 kg` | **Never** | **`−1,710 kg` (LOSS)** | **NEVER MAKE — ALWAYS IMPORT!** One `44 kg` suitcase of pure anhydrous salts beats a `1,000-ton` toxic perchlorate leach plant (`Haifa` / `Yara Krista`). |

---

## 6. Complete Verified COTS & NASA Product Reference Matrix

| Subsystem | Recommended Existing Product / TRL Basis | Verified Key Spec | Official Link |
|---|---|---|---|
| **Liquid-Cooled Horticultural LEDs** | Agnetix PHENOM / ZENITH; Oreon Embrace/Monarch | `3.2–4.2 µmol/J`, `80–100%` hydronic heat capture | [agnetix.com](https://agnetix.com/) · [oreon-led.com](https://www.oreon-led.com/) |
| **Automated pH/EC/DO Dosing & Sensors** | Bluelab Pro Controller + PeriPod; Atlas Scientific EZO | Closed-loop peristaltic dosing, industrial I²C/RS-485 probes | [bluelab.com](https://bluelab.com/) · [atlas-scientific.com](https://atlas-scientific.com/) |
| **Reusable Root Support (Zero Plugs)** | Autoclavable Silicone Clone Collars + CropKing NFT | Steam-sterilizable (`121°C`), zero disposable rockwool waste | [ezclone.com](https://www.ezclone.com/) · [cropking.com](https://www.cropking.com/) |
| **Mercury-Free Inline Disinfection** | AquiSense PearlAqua Micro / Deca UV-C LED | `12–24 V DC`, `10,000 h`, `≥ 4-log` pathogen kill, instant-on | [aquisense.com](https://www.aquisense.com/) |
| **Biological Urine NPK Recovery** | VunaNexus / Eawag Aurin Reactor | Aerated AOB/NOB nitrification + GAC + vacuum distillation | [vunanexus.com](https://www.vunanexus.com/) · [eawag.ch](https://www.eawag.ch/en/department/eng/projects/vuna/) |
| **Modular Plasma $\text{HNO}_3$ / Nitrate** | N2 Applied Modular Plasma Unit (NEMS / NEO) | `~50 kWh/kg N`, air + water + electricity → liquid nitrate/acid | [n2applied.com](https://n2applied.com/) |
| **Aerogel Thermal Insulation** | Aspen Aerogels Spaceloft® / Pyrogel® XTE | `k = 0.014 W/m·K` (25°C) to `0.020 W/m·K` (300°C), NASA heritage | [aerogel.com](https://www.aerogel.com/) |
| **Retractable Night Thermal Screens** | Ludvig Svensson Harmony / Luxous / Obscura | Aluminized IR-reflective night blanket (`-45%` to `-72%` night loss) | [ludvigsvensson.com](https://www.ludvigsvensson.com/) |
| **Pneumatic Transparent Skylights** | Vector Foiltec Texlon® 3-Layer ETFE | `85–95%` PAR transmission, `U = 1.4–1.8 W/m²·K` (daytime) | [vector-foiltec.com](https://www.vector-foiltec.com/) |

---

## 7. Reproducibility & Linked Modeling Source

All tables and figures supporting this document are generated deterministically (20/20 automated `pytest` physics & conservation invariants passing) in the companion research package:
- Soil Hydraulics & xESM Core: `Mars_Regolith_Computational_Research_Package/v2_PPACS_xESM/src/hydraulics.py` & `xesm_model.py`
- Zero-Magic Piping, Palatable Menu, ISRU Consumables & Waterfall: `Mars_Regolith_Computational_Research_Package/v2_PPACS_xESM/src/engineering_optimization.py`
- Figures 1–7 (`300 DPI`): `Mars_Regolith_Computational_Research_Package/v2_PPACS_xESM/figures/`
