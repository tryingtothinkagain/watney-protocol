# Arcadia Planitia Outpost — Bottom-Up Space Economics & Cost Accounting (`Ax = b`)

> **Status:** Authoritative Economic & Unit-Cost Reference Specification (`Alpha–Era 3`)  
> **Companion Data Table:** [`docs/science/OUTPOST_UNIT_ECONOMICS.csv`](OUTPOST_UNIT_ECONOMICS.csv) *(54 machine-readable unit-cost & component-share rows for `hydro_sim.gd`, billing UI, and NPC dialogue)*  
> **Ground-Truth Inputs Audited:** [`docs/MANIFEST.csv`](../MANIFEST.csv) (`255,487.06 kg` across Ships 1–4), [`docs/science/SITE_POWER_AND_EPHEMERIS.md`](SITE_POWER_AND_EPHEMERIS.md) (`3 × 40 kWe` FSP, `320 m²` ROSA, `250 kWh` BESS, `250 L/sol` Rodwell), [`game/scripts/site/site_builder.gd`](../../game/scripts/site/site_builder.gd) & [`airlock_controller.gd`](../../game/scripts/site/airlock_controller.gd) (exact hab/lab/airlock geometry), [`game/scripts/hydro/hydro_sim.gd`](../../game/scripts/hydro/hydro_sim.gd) (crop yields, LED/pump/autoclave wattages, 4 L stock jugs, rockwool plugs), and [`docs/design/CREW_AND_OUTPOST_BIBLE.md`](../design/CREW_AND_OUTPOST_BIBLE.md).  
> **Commercial Governance Lock (`D-023`):** The commercial site operator (**Meridian Site Services**) is **hyper-competent, risk-literate, and strictly break-even capitalist** — *not* a cartoon villain. Every utility tariff, lab lease, oxygen bill, and commissary grocery price below represents **open-book WACC cost recovery** (amortized CapEx + freight + commercial launch/surface underwriting insurance + operator labor + `4%` pantry handling). Mars physics alone makes break-even prices terrifying; no villain markup is needed. And when the player proves genuinely cheaper local calories, Meridian rationally pays **Ship 5 Manifest Displacement Rebates** because freeing cargo mass helps the operator break even too.

---

## Provenance Legend (`docs/PROVENANCE.md` Alignment)

Every figure in this specification and in `OUTPOST_UNIT_ECONOMICS.csv` carries a canonical [`docs/PROVENANCE.md`](../PROVENANCE.md) tag, mapped cleanly to aerospace financial modeling conventions:

| Canonical Tag | Shorthand | Meaning in This Accounting Model |
| :--- | :---: | :--- |
| **`measured`** | `[P]` | Published NASA / SpaceX / peer-reviewed / commercial underwriting value used as stated (e.g., `0.84 kg O₂/CM-d` NASA BVAD, `306 kg/m³` packed food density, `9.4 kWh/kg O₂` ISS OGA, `100 t` / `~1,000 m³` Starship V3 spec, `5–15%` commercial launch hull insurance). |
| **`fitted`** | `[P→E]` | Exact arithmetic derivation, unit conversion, or `Ax = b` coupled linear-system solution computed directly from `measured` inputs and `MANIFEST.csv` / `hydro_sim.gd` constants (solver relative residual $\|A\mathbf{x}-\mathbf{b}\|_\infty / \|\mathbf{b}\|_\infty = 1.56 \times 10^{-16}$). |
| **`assumed`** | `[E]` | Transparent first-principles commercial engineering or financial assumption where no single public Mars contract exists yet (e.g., `8.0%` project WACC, `$20M` commercial Starship tanker flight, `45%` Ship 5 manifest opportunity premium, `4%` pantry handling fee). |
| **`placeholder`** | `[D]` | Gameplay design tuning lever (e.g., player-set pricing sentiment thresholds, morale/favor elasticities, Ship 5 rebate share) clearly separated from physical cost recovery. |

---

## 1. Executive Summary — Headline Mars Unit Economics (`Low / Baseline / High`)

Running a 3-habitat, 12-crew outpost in Arcadia Planitia (`39.8° N, 202.1° E`) requires **`255.49 t`** of Earth-launched capital equipment across **4 Starship V3 flights** (`2031–2037`), representing **`$2.24 billion`** (`fitted`) in fully financed, insured landed CapEx and **`$445.6 million / Earth-year`** (`fitted`) in annualized break-even operating burn (`$37.1M / crewmember-year` exogenous burn; compare NASA ISS at `~$3.1B/yr` for 7 crew!).

| Economic Metric | Unit | Low Case *(Mature V3)* | **Baseline Canonical** *(2030s Arcadia)* | High Case *(FOAK / Hard Mkt)* | Tag |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **Starship V3 Mars Mission Total Cost** | `$M / ship` | `$188.5M` | **`$431.8M`** | `$1,062.2M` | `fitted` |
| **Earth→Mars Marginal Freight (`100 t` Cap)** | `$/kg` | `$1,884.62` | **`$4,317.84`** | `$10,621.87` | `fitted` |
| **Earth→Mars Volumetric Tariff (`800 m³`)** | `$/m³` | `$209,402` | **`$539,730`** | `$1,517,410` | `fitted` |
| **Realized Ships 1–4 Freight (`63.9%` Load)** | `$/kg` | `$2,950.63` | **`$6,760.17`** | `$16,629.99` | `fitted` |
| **Electricity — Blended Outpost Tariff** | `$/kWh` | `$62.69` | **`$145.46`** | `$427.37` | `fitted` |
| **Electricity — Night / Storm FSP Baseload** | `$/kWh` | `$63.21` | **`$146.04`** | `$429.27` | `fitted` |
| **Electricity — Daytime Clear-Sky ROSA TOU** | `$/kWh` | `$44.65` | **`$106.63`** | `$312.33` | `assumed` |
| **Potable / DI Utility Water (Blended Loop)** | `$/L` | `$89.78` | **`$212.11`** | `$609.38` | `fitted` |
| **Fresh Rodwell Meltwater (Marginal)** | `$/L` | `$117.29` | **`$275.29`** | `$789.39` | `fitted` |
| **Breathable Oxygen — Full ECLSS Delivered** | `$/kg O₂` | `$5,123.63` | **`$11,875.84`** | `$33,506.39` | `fitted` |
| **Pure Electrolytic Oxygen (Tank Valve)** | `$/kg O₂` | `$2,756.36` | **`$6,379.73`** | `$17,989.78` | `fitted` |
| **Metabolic Oxygen per Human-Sol (`0.863 kg`)** | `$/CM·sol` | `$4,422.17` | **`$10,249.95`** | `$28,919.12` | `fitted` |
| **Metabolic Oxygen per Human-Hour** | `$/CM·hr` | `$179.33` | **`$415.65`** | `$1,172.72` | `fitted` |
| **Cost per Single Human Breath on Mars** | `$/breath` | `$0.1993` | **`$0.4618`** | `$1.3030` | `fitted` |
| **EVA Airlock Cycle (90% Scavenged Gas)** | `$/cycle` | `$3,704.93` | **`$8,583.70`** | `$24,213.85` | `fitted` |
| **Un-Scavenged Dumb Airlock Blowdown** | `$/dump` | `$37,049.26` | **`$85,836.97`** | `$242,138.46` | `fitted` |
| **Pressurized Habitat Lease (Gross Area)** | `$/m²·sol` | `$158.23` | **`$398.61`** | `$1,206.03` | `fitted` |
| **H2 Player Agronomy Lab (`28.0 m²` Gross)** | `$/sol` | `$4,430.54` | **`$11,161.10`** | `$33,768.96` | `fitted` |
| **Fully Burdened Mars Specialist Crew-Hour** | `$/crew-hr` | `$5,097.46` | **`$11,898.19`** | `$32,795.37` | `fitted` |
| **Fully Burdened Crew-Sol (`$31.7M/yr`)** | `$/crew-sol` | `$38,231` | **`$89,236`** | `$245,965` | `fitted` |
| **Earth Shelf-Stable Food — Direct Edible** | `$/kg edible` | `$2,722.03` | **`$6,404.28`** | `$16,385.44` | `fitted` |
| **Earth Food — Meridian Commissary Dry/Wet** | `$/kg` | `$2,948 / $3,180` | **`$7,027 / $7,580`** | `$18,324 / $19,772` | `fitted` |
| **Earth Food — True Shadow Cost (w/ Ship 5 Opp)** | `$/kg edible` | `$3,525.60` | **`$9,583.10`** | `$28,759.24` | `fitted` |
| **Earth Food — Direct / Shadow per 1,000 kcal** | `$/1,000 kcal` | `$962 / $1,247` | **`$2,264 / $3,388`** | `$5,793 / $10,168` | `fitted` |
| **Rockwool Plug: Earth Vol-Lim → Auto → Kwame** | `$/plug` | `$87.76 → $14.57 → $2.93` | **`$227.70 → $36.66 → $6.46`** | `$645 → $102 → $17.84` | `fitted` |
| **Player Lettuce (`hydro_sim.gd`): Day-1 → Opt Cash** | `$/kg fresh` | `$12,504 → $4,274` | **`$29,167 → $9,947`** *(Var `$5,847`)* | `$82,664 → $28,022` | `fitted` |
| **Norland Potato: Alpha DWC → Era-2 → Era-3** | `$/kg fresh` | `$30,930 → $3,546 → $412` | **`$43,230 → $5,931 → $859`** *(Cash)* | `$199k → $22.6k → $2,350` | `fitted` |

> **The Three Punchlines Every System & Dialogue Writer Needs to Know:**
> 1. **Every breath you take in H2 costs `46.2 cents` (`$415.65/hr`, `$10,250/sol`).** Venting an un-scavenged airlock dumps **`$85,837`** of O₂ and N₂/Ar straight into the Martian sky.
> 2. **Meridian's BizDev executive is mathematically RIGHT on Day 1:** An unoptimized `20 t` Earth-supplied Mars greenhouse running on nuclear power has a **`26.9-year` simple payback** (`$110.2M` CapEx ÷ `$4.1M/yr` net savings — matching the *"27 goddamn years"* BVAD / Ho et al. 2022 line in `CREW_AND_OUTPOST_BIBLE.md` §9!), and Day-1 unoptimized lettuce loses money at `$29,167/kg` cash-OpEx.
> 3. **Optimization flips the physics:** Combining **3-tier fixed-LED stacking** (`3×` less lease/kg), **Kwame's `$6.46` Martian basalt wool** (`97.2%` cheaper than volume-limited `$227.70` Earth plugs!), **Ollie's zero-dump dosing**, **Tessa/Keiko salt recovery**, and **Daytime ROSA TOU power (`$106.63/kWh`)** drives Mid-Alpha Lettuce down to **`$9,947/kg` cash-OpEx (`$9,597/kg` net of O₂; `$5,847/kg` marginal variable)** — matching Earth's `$9,583/kg` shadow cost! Then **Era-2 Bermed Ag Bays (`$5,931/kg` cash potato)** and **Era-3 Orbital Solar Mirrors (`$859/kg` potato, `<$1,120/1,000 kcal`)** permanently shatter Earth lift!

---

## 2. Earth-to-Mars Freight Model (`$/kg` vs. `$/m³` & Manifest Opportunity Cost)

### 2.1 Bottom-Up SpaceX Starship V3 Mars Mission Cost

Each Earth–Mars synodic transfer window (`779.94 Earth days` / `759.07 sols`, `measured`, `SITE_POWER_AND_EPHEMERIS.md` §4.1) permits **1 Starship V3 departure** (`100,000 kg` surface cap, `docs/MANIFEST.md`). Unlike LEO Starlink flights that reuse a ship 100×, a Mars Starship is locked up for `26+ months` (Ships 1–3 remain parked/repurposed on Mars; Ship 4 sits upright on the ICON Project Olympus Pad awaiting ISRU return).

| Mission Cost Element | Low Case | **Baseline Canonical** | High Case | Tag | Basis / Benchmark |
| :--- | ---: | ---: | ---: | :---: | :--- |
| Mars-Configured Starship V3 Vehicle (1×) | `$55.0M` | **`$95.0M`** | `$180.0M` | `assumed` | Deep-space TPS, header tanks, ECLSS/solar mods; single-deployment/long-lockup amortization |
| LEO Orbital Refueling Tankers (`8 / 10 / 12` flights) | `$80.0M` *(8×$10M)* | **`$200.0M`** *(10×$20M)* | `$480.0M` *(12×$40M)* | `assumed` | `~1,200 t` LOX/LCH₄ refilled in LEO incl. boil-off (`measured` 5–10+ tanker SpaceX Mars architecture) |
| LEO Cryogenic Propellant Depot Allocation | `$12.0M` | **`$25.0M`** | `$50.0M` | `assumed` | Amortized orbital depot boil-off shields, docking adapters & station-keeping |
| Integration, Mars EDL Cert & 26-Mo Ground Ops | `$20.0M` | **`$40.0M`** | `$80.0M` | `assumed` | Payload integration, Starbase pad ops, DSN/EDL telemetry & trajectory ops |
| **Subtotal — Direct Pre-Insurance Mission Cost** | **`$167.0M`** | **`$360.0M`** | **`$790.0M`** | `fitted` | — |
| Launch, Transit & Mars EDL Hull Insurance | `$10.9M` *(6.5%)* | **`$37.8M`** *(10.5%)* | `$118.5M` *(15.0%)* | `measured` | 2024–2025 commercial space underwriting: `5–7%` mature LEO, `10–15%` frontier/unproven EDL |
| FAA Commercial Third-Party Liability (TPL) | `$1.5M` | **`$2.0M`** | `$3.0M` | `measured` | Commercial launch TPL (~`0.5–1.0%` of `$200M–$300M` MPL policy limit) |
| **Subtotal — Insured Mission Cost** | **`$179.4M`** | **`$399.8M`** | **`$911.5M`** | `fitted` | — |
| Financing / Interest During Construction (IDC) | `$9.1M` *(6%, 0.85y)* | **`$32.0M`** *(8%, 1.0y)* | `$150.7M` *(12%, 1.35y)* | `assumed` | WACC carry from launch-slot cash commitment through Mars landing/commissioning |
| **TOTAL LANDED STARSHIP MISSION COST** | **`$188.5M`** | **`$431.8M`** | **`$1,062.2M`** | `fitted` | **Baseline Composition:** `83.4%` direct, `9.2%` insurance, `7.4%` financing/IDC |

### 2.2 Mass-Limited vs. Volume-Limited Tariffs (Dimensional Weight Rule)

Starship V3 provides `~1,000–1,083.5 m³` internal payload volume (`measured`, SpaceX V3 spec). Accounting for structural tie-downs, offload ramps, cylindrical nose taper, and handling clearances (`80%` usable Baseline → **`800 m³`**; Low `900 m³`, High `700 m³`):

- **Marginal Commercial Mass Tariff (`100,000 kg` Ship 5 Nameplate Cap):** **`$4,317.84 / kg`** (`$1,885–$10,622/kg`).
- **Marginal Commercial Volume Tariff (`800 m³` Usable Cargo Bay):** **`$539,730 / m³`** (`$209,402–$1,517,410/m³`).
- **Dimensional-Weight Breakeven Density ($\rho^*$):**
  $$\rho^* = \frac{100,000\text{ kg}}{800\text{ m}^3} = \mathbf{125.0\text{ kg/m}^3} \quad (\text{Low: } 111.1,\ \text{High: } 142.9\text{ kg/m}^3)$$
- **Meridian's Freight Billing Rule (Standard Aviation/Maritime Dimensional Weight):**
  $$\text{Chargeable Mass} = \max\!\left(m_{\text{actual}},\ V_{\text{stowed}} \times 125.0\text{ kg/m}^3\right)$$
  - **Dense Hardware & Liquid Concentrates (`> 125 kg/m³`):** FSP reactors, pumps, CNC machines, and `100×` Hoagland Part A/B jugs (`~1,210 kg/m³`) are strictly **mass-limited** (`$4,317.84/kg`).
  - **Packaged Mars Shelf-Stable Food (`306 kg/m³`, `measured` NASA BVAD Table 4-47):** On an uncrewed `800 m³` cargo Starship, food (`306 > 125 kg/m³`) is **mass-limited on the ship** — *however*, on a **crewed ship** (where crew transit cabins, bunks, and ECLSS consume `~750 m³`, leaving only `~250 m³` of climate-controlled pantry/cargo volume → `$1.73M/m³` crewed volumetric rate!), food approaches the volumetric ceiling, AND on Mars it occupies **`43.1 m³`** of **pressurized, heated habitat basement pantry** for an average of `428 sols`!
  - **Low-Density Consumables (`< 125 kg/m³`) — THE ROCKWOOL SHOCK:** Sterile basalt rockwool plugs (`HYD-RWK-01`: `0.85 kg` per 30-pack, dry bulk density **`~70 kg/m³`** `measured`) occupy `0.01214 m³` per pack → chargeable dimensional weight is **`1.518 kg`** (`1.79×` actual mass!!). Shipping fluffy rockwool air from Earth inflates freight from `$122.82/plug` (mass-only) to **`$218.94/plug` direct (`$227.70/plug` commissary)**! Empty HDPE NFT channels (`~85 kg/m³`) suffer the same `1.47×` volumetric surcharge.

### 2.3 Realized Ships 1–4 Load Factor (`docs/MANIFEST.csv` Audit)

Actual outpost infrastructure across Ships 1–4 did **not** fly at 100% mass cap because Ships 3 and 4 carried crew transit decks and executed fast Type-I crew trajectories (`175 d`, `Δv_TMI = 5.33 km/s` on Ship 4):

| Ship # | Window | Role | Manifested Earth Mass (kg) | % of 100 t Cap | Realized Baseline Freight (`$/kg`) | Tag |
| :---: | :---: | :--- | ---: | ---: | ---: | :---: |
| **Ship 1** | `2031` | Uncrewed FSP-1/2, ROSA, Excavator, 3D Printer, Rodwell | `70,600.00` | `70.6%` | `$6,115.92` | `fitted` |
| **Ship 2** | `2033` | Uncrewed FSP-3, Sabatier ISRU, SEV-1, 3-Hab Airlocks/Liners/Decks | `77,854.00` | `77.9%` | `$5,546.07` | `fitted` |
| **Ship 3** | `2035` | Crewed Wave 1 (4 Pioneers), 3-Hab MEP/ECLSS, Comms, H1 Interiors | `47,813.14` | `47.8%` | `$9,030.65` | `fitted` |
| **Ship 4** | `2037` | Crewed Wave 2 (8 Crew incl. Player), H2/H3 Interiors, Hydro Lab, 26-Mo Supplies | `59,219.92` | `59.2%` | `$7,291.20` | `fitted` |
| **Ships 1–4 Total** | `2031–37` | **4 Starships (`$1,727.1M` total freight)** | **`255,487.06`** | **`63.9%`** | **`$6,760.17`** *(Uncrewed `$5,817`, Crewed `$8,068`)* | `fitted` |

---

## 3. Full Outpost Capital & Operating Cost Rollup (`255.49 t` Audited)

Every single one of the `116` Earth-launched line items in [`docs/MANIFEST.csv`](../MANIFEST.csv) is assigned cleanly to an accounting cost center (zero omissions, zero double-counting). Flight packaging (`11,200 kg`, `4.38%`) is allocated pro-rata across cargo mass; `18,050 kg` of bulk storage & critical spares is allocated across operational subsystems (`22%` Power, `8%` Water, `18%` ECLSS/ISRU, `42%` Hab/Site Ops, `10%` Tenant Labs). Per GAAP/IFRS fixed-asset discipline, `50%` of the reusable heavy construction fleet (`Excavator`, `3D Printer`, `Sinterer`, `Offload Crane` = `26,950 kg`) is capitalized against H1–H3 while `50%` is held as Era-2 expansion fleet residual value (`CREW_AND_OUTPOST_BIBLE.md` §1.4). Tenant-owned science bays (`9,000 kg`) and TIST's H2 Hydro Lab (`1,878.2 kg`) are paid by their sponsors and strictly excluded from Meridian's site utility rates!

| Outpost Subsystem (Meridian Site Assets) | Manifest Mass incl. Pkg & Spares (kg) | Earth Hardware CapEx (`$M`) | Realized Landed Freight (`$M`) | Total Landed CapEx w/ Ins & IDC (`$M`) | Useful Life (Earth-yr) | Exogenous Daily Cost (`$/sol`)* | Tag |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Nuclear Power (`3 × 40 kWe` FSP + PMAD + Trunk)** | `29,166.6` | `$247.4M` | `$197.2M` | `$492.4M` | `12.0` *(derated)* | `$222,275` | `fitted` |
| **H1 Substation & `250 kWh` Li-Ion BESS** | `5,147.7` | `$17.8M` | `$34.8M` | `$56.1M` | `9.0` | `$29,642` | `fitted` |
| **ROSA Solar Field (`4 × 80 m²` + MPPT)** | `4,351.8` | `$16.9M` | `$29.4M` | `$49.6M` | `15.0` | `$20,182` | `fitted` |
| **Water System (Rodwell + Pipe + H1 RO/IX Core)** | `8,622.0` | `$33.7M` | `$58.3M` | `$98.5M` | `10.0` | `$48,983` | `fitted` |
| **Oxygen & Air ECLSS (`3-Hab` CDRA + 35% Sabatier/LOX/ZBO + COPV)** | `13,398.4` | `$73.5M` | `$90.6M` | `$178.3M` | `10.0` | `$88,692` | `fitted` |
| **Ascent Propellant ISRU (65% Sabatier/LOX/ZBO + CH₄ Tank)** | `8,615.7` | `$44.8M` | `$58.2M` | `$111.7M` | `10.0` | `$55,539` | `fitted` |
| **Habitat Pressurized Shells (50% Constr. Fleet + Binder + Airlocks/Liners/Decks/MEP)** | `86,303.4` | `$115.1M` | `$583.4M` | `$720.8M` | `20.0` *(Old Town)* | `$262,859` | `fitted` |
| **Site Common Ops (SEV-1, Bots, Lasercomm, Ka Dish, CNC Shop, Medbay)** | `20,383.6` | `$87.2M` | `$137.8M` | `$241.9M` | `12.0` | `$109,185` | `fitted` |
| **3-Hab Crew Living Interiors & Libraries (`256` Books)** | `11,250.0` | `$16.0M` | `$76.1M` | `$95.1M` | `12.0` | `$42,953` | `fitted` |
| **Crew Outbound Transit Cabins & `16×` Mars xEMU Suits** | `16,460.0` | `$54.0M` | `$132.8M` | `$197.2M` | `2.8` *(tour+suits)* | `$244,406` | `fitted` |
| **TOTAL MERIDIAN SITE CAPITAL ASSETS** | **`203,699.2`** | **`$706.4M`** | **`$1,398.6M`** | **`$2,241.6M`** | — | **`$1,124,715 / sol`** | `fitted` |

*\*Exogenous daily cost includes annualized Capital Recovery Factor (`CRF` at `8.0%` WACC over useful life) PLUS **`3.0%/yr` commercial Mars surface hull & liability underwriting insurance** (`assumed`, scaled from high-risk offshore/aerospace hull rates). Adding 12 crew compensation (`$687.5k/yr`), astronaut life/medevac insurance (`$250k/yr`), and ongoing Earth food/hygiene consumables brings total outpost break-even burn to **`$1,253,550/sol` (`$445.6M/Earth-yr`)**.*

---

## 4. Exact Coupled Recursive Utility System (`Ax = b`)

On Mars, utilities are mutually recursive: **Oxygen** needs **Electricity** + **Water** + **Mateo's Labor** + **ECLSS Bay Lease**; **Water** needs **Electricity** + **Mateo's Labor**; **Electricity** needs **Cal's Labor** + **Substation Bay**; and **Cal & Mateo's Labor** needs **Oxygen** + **Water** + **Electricity** + **Hab Berths** + **Earth Food**!

To eliminate all circularity and hand-waving, we formulate the outpost as an exact $5 \times 5$ Leontief input–output linear system $A\mathbf{x} = \mathbf{b}$ where:
$$\mathbf{x} = \begin{bmatrix} x_E\ (\$/\text{kWh}) & x_W\ (\$/\text{L}) & x_O\ (\$/\text{kg O}_2) & x_H\ (\$/\text{m}^2\cdot\text{sol}) & x_C\ (\$/\text{crew-hr}) \end{bmatrix}^T$$

### 4.1 Physical Coupling Matrix ($A$) — Tied 100% to Repo Physics

| Row | Utility Equation (Daily Balance per Sol) | Net Output ($Q_i$) | Coupled Internal Inputs (Off-Diagonals) | Exogenous RHS ($b_i$, Baseline `$/sol`) |
| :---: | :--- | :--- | :--- | ---: |
| **1** | **Electricity ($x_E$)** | `2,072.7 kWh/sol` (`84.2 kWe` avg: `1,870` FSP + `202.7` ROSA) | `20.0 m²` H1 substation bay, `1.8 crew-hr/sol` Cal + bot oversight | `$272,099` |
| **2** | **Potable/DI Water ($x_W$)** | `505.0 L/sol` (`250` Rodwell + `255` H1 RO reclaim) | `241.2 kWh/sol` (`9.8 kWe`), `22.0 m²` water bay, `1.2 crew-hr/sol` Mateo | `$48,983` |
| **3** | **Breathable Oxygen ($x_O$)** | `13.0 kg O₂/sol` (`10.36` metabolic + `2.64` airlock/leak/res.) | `221.0 kWh/sol` (`9.4` OGS + `7.6` CDRA kWh/kg), `15.80 L/sol` H₂O, `28.0 m²` ECLSS bays, `1.6 crew-hr/sol` Mateo/Cal | `$88,692` |
| **4** | **Hab Floor Lease ($x_H$)** | `1,399.2 m²` gross (`3 habs × 2 floors × 22.0 × 10.6 m`) | `541.6 kWh/sol` (`22.0 kWe` base HVAC/lighting/comms/med), `10.0 L/sol`, `1.41 kg O₂/sol` (leak + site airlocks), `7.4 crew-hr/sol` Nadya/Samira/Cal/Mateo | `$372,044` |
| **5** | **Crew-Hour ($x_C$)** | `7.5 billable hrs/crew-sol` (`-0.10` pad prop ops = `7.40`) | `59.69 kWh/sol` (`19.7` living + `40.0` return-ISRU prop), `31.0 L/sol` (`25` living + `6` ISRU), `0.8631 kg O₂/sol`, `58.3 m²` living floor/crew | `$39,270` |

> **Site Power Reconciliation (`SITE_POWER_AND_EPHEMERIS.md` §2.2):** Water (`9.8 kWe`) + O₂/ECLSS Air (`9.0 kWe`) + Hab Common (`22.0 kWe`) + 12 Crew Living (`9.6 kWe`) + Return ISRU Propellant (`19.5 kWe`) + Tenant Labs/Hydro/H3 Compute (`14.3 kWe`) = **`84.2 kWe` EXACTLY**.  
> **Solver Verification:** Solved via exact Gaussian elimination with partial pivoting in Python 3.13 (`rel_residual = 1.56 × 10⁻¹⁶`). Unrolling the Leontief inverse $A^{-1}\mathbf{b}_{\text{origin}}$ traces every cent back to its ultimate Earth-origin dollar (`hw_capex`, `freight`, `insurance`, `financing/WACC`, `crew_comp`, `earth_cons`).

---

## 5. Solved Utility Rates & Exact Cost Stacks (Baseline Canonical)

### 5.1 Electricity (`$/kWh`) — Cal MacLeod's Reactor Reality Check

- **Blended Outpost Tariff ($x_E$):** **`$145.46 / kWh`** (`Low $62.69` — `High $427.37`)
- **Nighttime / Dust-Storm Fission Baseload (`3 × 40 kWe` FSP + 85% BESS):** **`$146.04 / kWh`**
- **ROSA Solar Field LCOE (`320 m²` @ `39.8° N`, `202.7 kWh/sol` annual avg):** **`$140.11 / kWh`**
- **Daytime Clear-Sky Surplus TOU Tariff (Meridian Peak-Shaving Rate):** **`$106.63 / kWh`** (`-26.7%` vs. blended! Offered during clear midday `08:00–17:00` when `22–35 kWe` ROSA peaks atop baseload FSPs to incentivize shifting H2 LED photoperiods and basalt-kiln runs out of battery/night hours!)

| Direct Cost Component (Blended `$145.46/kWh`) | `$/kWh` | % Share | Unrolled Primary Earth-Origin (`A⁻¹b`) | % Share |
| :--- | ---: | ---: | :--- | ---: |
| Hardware CapEx Amortization (`3× FSP + BESS + ROSA`) | `$32.20` | `22.1%` | Hardware CapEx (incl. embedded crew/bay hw) | `23.7%` |
| Earth→Mars Freight Amortization (`38.7 t` incl. pkg/spares) | `$25.19` | `17.3%` | Earth→Mars Starship Freight | `20.5%` |
| Commercial Launch/EDL + Surface Hull Insurance (`3%/yr`) | `$28.71` | `19.7%` | Commercial Insurance (Launch + Surface + Life) | `21.7%` |
| Financing / Project WACC (`8.0%` + IDC carry) | `$45.18` | `31.1%` | Financing / WACC Capital Cost | `34.0%` |
| Cal MacLeod & Bot Operator Labor (`1.8 crew-hr/sol`) | `$10.33` | `7.1%` | Crew Direct Salary & Earth Consumables | `0.2%` |
| H1 Substation Bay Pressurized Lease (`20 m²`) | `$3.85` | `2.6%` | — | — |
| **TOTAL BLENDED ELECTRICITY** | **`$145.46`** | **`100.0%`** | **TOTAL (EXACT RECONCILIATION)** | **`100.0%`** |

> **Why Insurance + Financing Are 55.7% of Mars Power:** Even after commercial serial FSPs drop to `$75M/unit`, paying `10.5%` EDL underwriting + `3.0%/yr` Mars hull insurance + `8.0%` WACC over 12 years means **capital risk and insurance cost MORE per kilowatt-hour than the uranium reactor itself**!

### 5.2 Potable & DI Water (`$/L`) — Mateo Delgado's Loop

- **Blended Outpost Potable / DI Utility Tariff ($x_W$):** **`$212.11 / L`** (`Low $89.78` — `High $609.38`)
- **Marginal Fresh Rodwell Ice-Melt Cost (Unrecycled):** **`$275.29 / L`** (`0.788 kWh/L` ice melt + trace heat!)
- **Direct Cost Breakdown (`$212.11/L`):**
  - Rodwell + Heat-Traced Pipe + H1 RO/IX Hardware, Freight, Insurance & WACC: **`$97.00 / L` (`45.7%`)**
  - Electricity (`0.478 kWh/L` blended: `8.0 kWe` Rodwell + `1.8 kWe` RO/UV/IX): **`$69.47 / L` (`32.8%`)**
  - Mateo Delgado Operator Labor (`1.2 crew-hr/sol`): **`$28.27 / L` (`13.3%`)**
  - H1 Water Core Pressurized Bay (`22 m²`): **`$17.37 / L` (`8.2%`)**
- **Gameplay Consequence:** Dumping one `30 L` hydroponic bench sump down the waste drain because of pH/salt lockup flushes **`$6,363` of DI water** PLUS **`~$3,500` of 100× Hoagland stock** = **`~$9,860` per avoidable sump dump**! Meanwhile, keeping H2 humidity tight so Mateo reclaims `85%` of plant transpiration condensate cuts net water billing by **`85%`**!

### 5.3 Breathable Oxygen & Airlocks (`$/kg O₂`, `$/breath`, `$/airlock dump`)

- **Full Breathable Cabin Oxygen ($x_O$, Electrolysis + CDRA CO₂ Scrubbing + Air Loop + ZBO):** **`$11,875.84 / kg O₂`** (`Low $5,124` — `High $33,506`)
- **Pure Electrolytic O₂ at Tank Valve (Excl. CDRA/Air Loop — Photosynthesis Credit Rate):** **`$6,379.73 / kg O₂`**

| Oxygen Cost Component (Full ECLSS `$11,875.84/kg O₂`) | `$/kg O₂` | % Share | Physical Driver (`measured` / `fitted`) |
| :--- | ---: | ---: | :--- |
| ECLSS / Electrolysis / Sabatier-Share Hardware, Freight, Ins & WACC | `$6,822.43` | `57.4%` | `13.4 t` landed hardware (`3-hab` CDRA + 35% ISRU/LOX/ZBO + COPVs) |
| Electricity — PEM/OGS Water Electrolysis (`9.4 kWh/kg O₂`) | `$1,367.29` | `11.5%` | `measured` ISS OGA (`3.57 kW × 24 h / 9.2 kg/d = 9.32 kWh/kg`) |
| Electricity — CDRA CO₂ Scrubber, ZBO Cryo & Air Loop (`7.6 kWh/kg O₂`) | `$1,105.47` | `9.3%` | `4.0 kWe` across 3 habs scrubbing `12.33 kg CO₂/sol` |
| Water Feedstock (`1.215 L H₂O / kg O₂`) | `$257.71` | `2.2%` | Stoichiometric `1.125 L/kg` + `8%` purification/loss |
| Mateo Delgado & Cal Operator Labor (`1.6 crew-hr/sol`) | `$1,464.39` | `12.3%` | Zeolite bed swaps, OGS ORU maintenance, airlock seals |
| H1–H3 ECLSS Mechanical Bay Lease (`28 m²`) | `$858.55` | `7.2%` | Pressurized rack footprint across all 3 basements |
| **TOTAL BREATHABLE OXYGEN** | **`$11,875.84`** | **`100.0%`** | **Primary Earth Origin:** `21.8%` HW · `24.7%` Freight · `20.9%` Ins · `32.2%` WACC |

**Human & Airlock Consumption Ledger (Baseline):**
- **Per Human-Sol (`0.84 kg/d × 1.0275 = 0.8631 kg O₂/sol`, `measured` NASA BVAD):** **`$10,249.95 / sol`**
- **Per Human-Hour (`0.035 kg O₂/hr`):** **`$415.65 / hr`** (`$6.93 / minute`!)
- **Per Single Adult Breath (`15 breaths/min = 21,600/day`, `38.9 mg O₂/breath`):** **`$0.4618 / breath`** (`~46¢` per breath!)
- **Normal EVA Airlock Cycle (`18.0 m³` free volume @ `101.3 kPa`, `90%` NASA BVAD scavenge pump):** Vents `0.500 kg O₂` (`$5,936`) + `1.66 kg N₂/Ar` buffer (`$2,648` @ `25%` of pure O₂ separation cost) = **`$8,583.70 / cycle`**.
- **Un-Scavenged Emergency / Sloppy Airlock Blowdown (`0%` scavenge):** Vents `5.00 kg O₂` (`$59,356` — **5.8 full crew-sols of breathing oxygen!**) + `16.6 kg N₂/Ar` (`$26,481`) = **`$85,836.97 / blowdown`**!

### 5.4 Pressurized Habitat Lease (`$/m²·sol`) & Fully Burdened Crew Cost (`$/crew-hr`)

- **Pressurized Habitat Floor Lease ($x_H$):** **`$398.61 / m²·sol`** (`Low $158.23` — `High $1,206.03`) across `1,399.2 m²` gross interior (`site_builder.gd` L44–47).
  - **H2 Player Agronomy Lab (`LAB B-04`, `5.275 × 4.15 m = 21.89 m²` net, `28.0 m²` gross incl. `27.9%` shared spine/corridor/MEP load):** **`$11,161.10 / sol`** (`$509.84 / net m²·sol`, or `$334,833 / 30-sol month`).
  - **1 Crewmember Living Allocation (`58.3 m²` berth + shared lounge/galley/hygiene):** **`$23,239 / sol`**.
- **Fully Burdened Mars Specialist Crew Cost ($x_C$):** **`$11,898.19 / crew-hr`** (`7.5` billable hrs/sol → **`$89,236 / crew-sol`** = **`$31.72M / Earth-year`** per person!).
  - *Breakdown of `$89,236 / crew-sol`:* Berth & Living Lease (`$23,239`, `26.0%`) + Outbound Starship Seat/Transit/Suits (`$20,367`, `22.8%`) + Return Ascent ISRU Propellant Plant & Power (`$10,447`, `11.7%`) + Metabolic O₂ (`$10,250`, `11.5%`) + Earth Food & Hygiene Consumables (`$8,243`, `9.2%`) + Water Loop (`$6,575`, `7.4%`) + Berth Furniture (`$3,579`, `4.0%`) + Living Power (`$2,864`, `3.2%`) + Salary/Hazard Pay (`$1,934`, `2.2%`) + Life/Medevac Insurance (`$703`, `0.8%`) + Pad Ops (`$1,035`, `1.2%`).
  - *Notice:* Direct salary is only **`2.2%`** of having a human being alive and working on Mars! **`97.8%`** is life support, pressurized shelter, freight, insurance, and capital!

---

## 6. Earth-Shipped Shelf-Stable Food: Direct Cost vs. Opportunity Cost

Per [`docs/MANIFEST.csv`](../MANIFEST.csv) line 118 (`CRW-FOOD-02`, `measured`/`fitted` NASA BVAD Table 4-47), Wave 2's 12-crew 880-day food ration totals **`13,200 kg`** (`1.25 kg/CM-d` shipped = `0.67 kg` dry solids + **`0.26 kg` packaging tare [`20.8%`]** + `0.32 kg` retort moisture/variety → `0.99 kg` edible as-shipped, delivering `2,800 kcal/CM-d` = `2,240 kcal/kg shipped` / `2,828 kcal/kg edible`).

### 6.1 Cost Stack of `1 kg` of Earth Shelf-Stable Food on Mars (Baseline)

| Cost Layer | `$/kg` Shipped | `$/kg` Edible *(÷0.792)* | `$/1,000 kcal` | `$/Person·Sol` | Basis & Provenance |
| :--- | ---: | ---: | ---: | ---: | :--- |
| 1. Earth Space-Qualified Food + Processing | `$75.00` | `$94.70` | `$33.48` | `$96.33` | `assumed` NASA/ISS dehydrated & retort pouch food |
| 2. Launch/EDL Insurance (`10.5%`) + IDC (`8%`) on Food | `$14.51` | `$18.32` | `$6.48` | `$18.64` | `fitted` commercial transit underwriting + WACC |
| 3. Starship V3 Freight (`100 t` Cap) + `6%` CTB Stowage | `$4,576.91` | `$5,778.93` | `$2,043.26` | `$5,878.42` | `fitted` `$4,317.84/kg × 1.06` CTB tare |
| 4. Shelf-Life / Pouch-Failure / Waste Reserve (`8%`) | `$405.77` | `$512.33` | `$181.15` | `$521.15` | `assumed` `÷ (1 - 0.08)` over 880-day storage |
| **A. DIRECT LANDED COST (EX-WAREHOUSE)** | **`$5,072.19`** | **`$6,404.28`** | **`$2,264.37`** | **`$6,514.54`** | **`90.2%` of direct cost is Starship freight!** |
| 5. Mars Pressurized Pantry Dwell Rent (`306 kg/m³`, `428 sols`) | `$278.92` | `$352.17` | `$124.52` | `$358.24` | `fitted` `0.00163 m²/kg × 428.2 sols × $398.61/m²·sol` |
| 6. Meridian Break-Even Pantry Admin/Handling (`4%`) | `$214.04` | `$270.25` | `$95.56` | `$274.91` | `assumed` (`D-023`: zero cartoon-villain gouging!) |
| **B. MERIDIAN COMMISSARY RETAIL ANCHOR (DRY/EDIBLE)** | **`$5,565.15`** | **`$7,026.70`** | **`$2,484.45`** | **`$7,147.69`** | **Wet ISS Retort Pouch: `$7,580/kg` · Rehydrated Meal: `$3,798/kg`** |
| 7. **Ship 5 Manifest Displacement Opportunity Cost (`+45%`)** | `$2,238.71` | `$2,826.65` | `$999.42` | `$2,875.31` | `assumed` 26-mo NPV displaced capital on scarce Ship 5 |
| **C. TRUE SHADOW ECONOMIC COST (A + 5 + 7)** | **`$7,589.81`** | **`$9,583.10`** | **`$3,388.31`** | **`$9,748.08`** | **True planet-level cost of every Earth-shipped kg!** |

### 6.2 Why Mass & Volume Opportunity Cost on Ship 5 Matters

On a **once-every-26-months** Starship (`100 t` cap), every `13.2 t` (`43.1 m³`) of Earth pouch food consumed by a 12-person outpost is `13.2 t` that **cannot** carry productive Martian industrial assets (e.g., `3.5×` entire `320 m²` ROSA solar fields, or `1.5×` Rodwell water rigs, or `2×` SEV-1 rovers, or `7×` full H2 hydroponics laboratories!) that generate multi-year compounding output on Mars.

- **Direct Cash Savings to Meridian per kg of Earth Food Eliminated on Ship 5:** `$5,072.19` landed cost + `$278.92` pantry rent = **`$5,351.11 / kg shipped`**!
- **Meridian's Rational Ship 5 Manifest Rebate (`D-023`):** Meridian shares **50%** of verified Ship 5 freight + pantry savings with any local food supplier who verifiably reduces Ship 5's ration manifest → **`$2,675.55 / kg dry-equivalent food displaced`** paid directly to the player's operating ledger! Both Meridian and the player come out `$2,676/kg` ahead!

### 6.3 Mathematical Proof of Meridian's *"27-Year ROI"* (`CREW_AND_OUTPOST_BIBLE.md` §9, BVAD & Ho et al. 2022)

When Meridian's BizDev office calls the player in Act I claiming *"we ran BVAD and Ho et al. (2022) and the ROI was 27 goddamn years"*, **they aren't lying!** Check our exact solved math for a turnkey `20 t` Earth-shipped greenhouse bay supplying `50%` of 12-crew calories (`2,739 kg/yr` shipped food saved):
- **Landed Greenhouse CapEx (`20 t` × `$4,318/kg` + `$20M` hw + `10.5%` ins + `8%` IDC):** **`$110.2M`**
- **Gross Annual Earth-Food Savings (`2,739 kg/yr × $5,072/kg`):** **`$13.89M / yr`**
- **Unoptimized Nuclear Power OpEx (`~25 kWe` @ `$145.46/kWh`):** `$31.9M/yr` → **NEGATIVE cash flow (infinite payback!)**.
- **Even with Optimistic Era-2 `29.5%` Net Operating Margin (`$4.10M/yr` net cash flow after daytime TOU power, water & salts):**
  $$\text{Simple Payback} = \frac{\$110.2\text{M}}{\$4.10\text{M/yr}} = \mathbf{26.9\text{ Earth-Years}} \quad (\text{Negative NPV at } 8\%\text{ WACC!})$$
**Design Significance:** Meridian's spreadsheet is right *for brute-force Earth-supplied nuclear farming*. The player's entire Alpha–Era 3 game arc is **breaking the assumptions inside Meridian's spreadsheet** (vertical densification, in-situ Martian basalt wool, zero-dump chemistry, daytime ROSA TOU, bermed Ag Bays, and ultimately Era-3 Orbital Solar Mirrors)!

---

## 7. Player-Grown Mars Crops (`hydro_sim.gd` Ground-Truth Economics)

Every figure below uses exact `hydro_sim.gd` parameters (`14` hex-packed lettuce sites/tier on a `1.50 × 0.76 m` rack, `220 W × 70% = 154 W` twin-bar LED, `18 W` 30 L sump pump, `110 W / 190 W` DWC LEDs, `4.5 W / 7.0 W` air pumps, `0.198 kWh` 30-plug steam autoclave @ `87%` yield, `4 L` stock jugs @ `$5,827/L` A/B and `$5,160/L` acid).

We report **two distinct break-evens** so both macro-economists and the player's in-game P&L ledger are 100% honest:
1. **Full Economic Cost (`$/kg`):** Includes amortized TIST lab hardware CapEx (`1,878 kg` Ship 4 freight + `$2.2M` hw over 10 yr).
2. **Player Cash-Flow Break-Even (`$/kg` ex-sunk TIST HW):** What the player actually pays Meridian every month (electricity + water + nutrients + plugs + H2 lab lease), because TIST funded the starter lab hardware as an R&D grant (`CREW_AND_OUTPOST_BIBLE.md` §1.2).

| Crop & Operational Regime (`hydro_sim.gd`) | Yield / Cycle | Energy (`kWh/kg`) | Full Cost (`$/kg`) | **Player Cash OpEx (`$/kg`)** | **Cash Net of O₂ (`$/kg`)** | Marginal Var. OpEx (`$/kg`) | Cash Cost Shares *(Elec / Wtr / Nutr+Plug / Lease)* |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **Lettuce — Day-1 Unoptimized** *(1-Tier, Earth Plugs `$228`, 30 L Dump)* | `2.31 kg / 28 d` | `42.7` | `$37,359` | **`$29,167`** | `$28,816` | `$16,121` | `21%` Elec · `12%` Wtr · `22%` Salt/Plug · `45%` Lease |
| **Lettuce — Optimized Mid-Alpha** *(3-Tier Fixed LED, Kwame `$6.46` Wool, Zero-Dump, TOU)* | `7.35 kg / 28 d` | `27.6` | `$13,165` | **`$9,947`** | **`$9,597`** | **`$5,847`** | `30%` Elec · `7%` Wtr · `22%` Salt/Plug · `41%` Lease |
| **Dwarf Tomato — Day-1 Unoptimized** *(20 L Single, 1 Flush, 2 Dumps)* | `0.19 kg / 52 d` | `542.2` | `$343,089` | **`$259,854`** | `$258,242` | `$150,760` | `30%` Elec · `15%` Wtr · `12%` Salt/Plug · `42%` Lease |
| **Dwarf Tomato — Optimized Mid-Alpha** *(40 L Dual, 4-Flush, Tuned LED, Ollie A/B, TOU)* | `1.60 kg / 115 d` | `141.3` | `$71,125` | **`$44,408`** | **`$43,172`** | `$24,353` | `34%` Elec · `8%` Wtr · `13%` Salt/Plug · `45%` Lease |
| **Norland Potato — Day-1 Unoptimized** *(20 L Single, Static A/B, 1 Dump)* | `0.25 kg / 58 d` | `405.4` | `$260,867` | **`$190,310`** | `$187,987` | `$93,208` | `31%` Elec · `9%` Wtr · `9%` Salt · `51%` Lease |
| **Norland Potato — Optimized Mid-Alpha** *(40 L Dual, 2-Tier, Tuned LED, Ollie K/P, TOU)* | `0.76 kg / 56 d` | `128.3` | `$70,619` | **`$43,230`** | **`$41,299`** | `$22,670` | `32%` Elec · `8%` Wtr · `13%` Salt · `47%` Lease |
| **Norland Potato — Era-2 Bermed Ag Bay** *(4-Tier BPC Density, `25%` Lease, TOU)* | `8.74 kg / 56 d` | `31.9` | `$7,230` | **`$5,931`** | **`$4,617`** | `$5,643` | `51%` Elec · `13%` Wtr · `21%` Salt · `4%` Lease |
| **Norland Potato — Era-3 Orbital Mirrors** *(`$4/kWh` Sunlight, `$15/L` H₂O, Local Salts)* | `8.74 kg / 56 d` | `31.9` | `$911` | **`$859`** | **`~$694`*** | `$744` | `17%` Light · `7%` Wtr · `63%` Salt · `13%` Lease |

*\*Era-3 net O₂ figure uses Era-3 mirror-powered O₂ credit (`~$800/kg O₂` → `~$165/kg` credit) rather than Era-1 nuclear O₂ (`$6,380/kg O₂`, which would make Era-3 net cost negative `-$455/kg`!).*

### 7.1 Four Huge Engineering & Gameplay Takeaways From `hydro_sim.gd`

1. **Why Vertical Stacking + Kwame Wool + Zero-Dump Cut Lettuce COGS by `66%` (`$29,167 → $9,947/kg`):**
   - **Floor Lease (`45%` on Day 1)** is the #1 killer inside a crew habitat (`$398.61/m²·sol`). Locking fixed LED heights to stack **3 tiers** in the same `2.70 m²` bay cuts lease cost per kg by **`3×`** (`$13,045 → $4,094/kg`).
   - **Volumetric Rockwool Shock:** Imported Earth plugs cost **`$227.70/plug`** (`1.79×` Starship volume penalty!). Using the benchtop autoclave (`0.198 kWh` + `0.35 L` per 30 plugs, `87%` survival) slashes plug cost `84%` to **`$36.66/plug`**; partnering with Kwame & Nadya on **spun Martian basalt wool** crushes it `97.2%` to **`$6.46/plug`**!
   - **Zero-Dump + Tessa/Keiko Local Salts:** Eliminating 1 avoidable `30 L` sump dump saves `~$9,860` (`$4,268/kg` on Day 1!); Ollie's automated controller + Keiko's compost tea + Tessa's local `CaSO₄/MgSO₄` evaporites cut nutrient + water cost by `60%+`.
   - **Marginal Profitability Achieved in Alpha:** Once your core racks cover the `28 m²` fixed lab lease (aided by TIST SOP tranches & Samira's clinical wellness retainers), every additional kilogram of Optimized Lettuce costs only **`$5,847/kg` variable (`$5,497/kg` net of O₂)** — **beating Earth Commissary Dry (`$7,027/kg`), Wet Retort (`$7,580/kg`), AND Earth Shadow Cost (`$9,583/kg`)!**
2. **Why Alpha DWC Tomatoes & Potatoes Are High-Value Specialty Crops (Not Bulk Calories Yet):**
   - Look at `hydro_sim.gd`'s DWC light geometry: a single `20 L` bucket runs a `110 W × 85% = 93.5 W` LED over `~0.12 m²` (`780 W/m²`!) — burning `405–542 kWh/kg`! Moving to **40 L dual tubs + 4-flush cherry tomato harvests + Mei's PAR-tuned dimmer (`95 W` shrouded)** cuts DWC COGS by **`77–83%`** (`$260k → $44k/kg`), making them profitable **specialty morale / sponsor / clinical-nutrition crops** (fresh roasted potatoes for Cal, lycopene cherry tomatoes for Samira, TIST SOP-201/202 payouts) while teaching the exact canopy-density physics needed to design **Era-2's 4-Tier Bermed Ag Bays (`$5,931/kg` potatoes)**!
3. **Why Era-2 Bermed Ag Bays Break Earth Lift on Mass (`$5,931/kg` vs `$6,404–$9,583/kg`):**
   - Moving staple potatoes out of expensive human-rated crew habs (`$399/m²·sol`) into low-ceiling regolith-bermed agricultural arches (`~$100/m²·sol`, `4-tier BPC` packing `8.74 kg/m²`) drops cash-OpEx to **`$5,931/kg` (`$4,617/kg` net of O₂)** — **beating Earth food on mass!**
4. **Why Era-3 Orbital Mirrors Break the Energy Wall on Pure Calories (`$859/kg` = `$1,116 / 1,000 kcal`):**
   - Even in Era 2, `$106.63/kWh` daytime nuclear/solar electricity makes `31.9 kWh/kg` potatoes cost `$7,702 / 1,000 kcal` vs Earth's `$2,264–$3,388 / 1,000 kcal`. Deploying **Era-3 Orbital Solar Mirrors** (`$4/kWh` concentrated sunlight) drops Martian potatoes to **`$859/kg` (`$1,116 / 1,000 kcal`)** — crushing Earth lift by **`2–3×` on pure calories** and unlocking permanent Martian cities!

---

## 8. Player-Set Food Pricing Model & Commissary Competition (`placeholder` `[D]`)

Once TIST intro milestones taper off in Act II, the player sets their own **per-kg menu prices (`$/kg`)** on the H2 Lab PC terminal for direct sales to crew, sponsor wellness budgets (Samira's medbay, TIST, geology/compute firms), and Meridian's commissary buyback desk.

### 8.1 Reference Price Bands & Market Clearing Mechanics (Baseline Anchor)

| Crop Category | Player Cash Break-Even (Opt.) | Crew Fair Price *(High Morale & Favors)* | Meridian Reference Anchor *(Market Clearing)* | Luxury / Specialty Ceiling *(Slow Sales)* | Price-Gouging Threshold *(Resentment + Boycott)* |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Fresh Salad Greens (Lettuce)** | `$9,947 / kg` *(Var `$5,847`)* | **`$7,500 – $9,500 / kg`** *(`$1,300–$1,660 / 175 g head`)* | **`$9,583 / kg`** *(Earth Shadow / Wet Pouch + Freshness)* | `$11,000 – $13,000 / kg` | **`> $13,500 / kg`** *(Crew eat commissary pouches instead!)* |
| **Fresh Cherry Tomatoes** *(High-value culinary/lycopene)* | `$44,408 / kg` *(or `$14k` w/ TIST Co-Pay)* | **`$18,000 – $26,000 / kg`** *(Small `100 g` punnets: `$1,800–$2,600`)* | **`$30,000 / kg`** *(Unshippable fresh specialty + Samira Wellness Co-Pay)* | `$35,000 – $45,000 / kg` | **`> $48,000 / kg`** *(Only bought for birthdays/VIP events)* |
| **Fresh Baby Norland Potatoes** *(Comfort / Cal & Nadya favorite)* | `$43,230 / kg` *(Era-2: `$5,931`)* | **`$12,000 – $18,000 / kg`** *(Era-2 bulk: `$5,500–$6,800`)* | **`$22,000 / kg`** *(Alpha specialty) / `$7,027` (Era-2 staple)* | `$28,000 / kg` *(Alpha)* | **`> $32,000 / kg`** *(Alpha) / `> $8,500` (Era-2)* |

### 8.2 Gameplay Feedback Loops Driven by Player Pricing

| Pricing Strategy vs. Anchor | Crew Demand & Sell-Through | Crew Morale & Bench-Hour Favors | Meridian & Ship 5 Manifest Response (`D-023`) |
| :--- | :--- | :--- | :--- |
| **Below Fair Price** *(Loss-leader / Crew Solidarity, `< 85%` Anchor)* | `100%` instant sell-out across H1–H3; zero spoilage. | **+25% Morale; Free/Discounted Favors:** Ollie prioritizes dosing firmware, Nadya waives CNC shop labor, Tessa runs free 50 mL ICP assays! | Meridian verifies Earth-pouch displacement and credits **`$2,676 / kg dry-equiv`** Ship 5 Manifest Rebate to your account! |
| **Crew Fair Price** *(`85%–105%` Anchor)* | `85–100%` steady weekly subscription demand (`~15–25 kg/mo` fresh greens + specialty punnets across 12 crew + sponsor wellness budgets). | **+10% Morale;** standard contractor rates; steady referrals from Samira's nutrition budget. | Full Ship 5 rebate accrual + positive TIST Act II solvency audit. |
| **Premium Margin** *(`105%–135%` Anchor)* | Demand drops `40–65%`; only high-budget sponsors (Samira clinical orders, birthdays) buy; unsold fresh greens risk fridge spoilage (`7–10 sols`). | **Neutral → Mild Grumbling** (*"Cheaper to eat Meridian's rehydrated kale..."*). | Partial Ship 5 displacement; slower greenhouse expansion approval. |
| **Price-Gouging** *(`> 140%` Anchor)* | Demand collapses `< 15%`; crew buy Meridian's break-even `$7,027/kg` commissary rations instead! | **-20% Morale; Contractor Pushback:** Nadya & Ollie bill full `$11,898/hr` commercial rates for any custom brackets or firmware help! | Meridian's BizDev sends a polite, icy audit note reminding you that **they** beat your prices without even growing anything! |

> **Gameplay Scaling Note (Optional UI Presentation):** The solved real-world numbers (`$145/kWh`, `$212/L`, `$11,876/kg O₂`, `$7,027/kg` Earth food, `$1,600/head` fresh lettuce) are **100% physically authentic** for a 12-person Mars outpost funded by `$30M+/yr` corporate/university sponsors (TIST's startup grant would realistically be **`$15M–$25M`** for a 26-month feasibility mandate!). Because every number is solved cleanly in `OUTPOST_UNIT_ECONOMICS.csv`, if the Creative Director ever wants a `÷100` visual currency scale ("Mars Credits") for UI readability, dividing every dollar figure uniformly preserves **100% of all ratios, margins, and physics** — though keeping **raw real Mars dollars (`$`)** makes NPC yelling (*"$85,837 for an un-scavenged airlock?!"*) hit like a freight train!

---

## 9. Verbatim "NPC Yelling Ammo" Sheet (100% `Ax = b` Verified)

Every single dollar, percentage, and physical unit below is pulled directly from the Baseline Canonical solution (`OUTPOST_UNIT_ECONOMICS.csv`).

> ### ⚡ Callum "Cal" MacLeod (H1 Power & ISRU Lead — *The Reactor Reality Check*)
> *"You left two `220-watt` grow bars burning over an empty bench all night, kid. That's **`$146.04` a kilowatt-hour** on fission baseload — you just vaporized **`$642`** lighting bare aluminum! You think I'm gouging you? Look at Meridian's open ledger: **`22%`** of that kilowatt-hour is the reactors themselves, **`17%`** is flying `39 tonnes` of nuclear iron and batteries across forty million miles on Starship, **`20%`** is Lloyd's of London launch-and-surface insurance, **`31%`** is the eight-percent money that paid for it, and **`7%`** is shipping **me** out here at **`$11,898` an hour** to keep the Stirling heads spinning. Run your photoperiod in clear Arcadia daylight on ROSA surplus and I'll drop you to **`$106.63` a kilowatt-hour**. Burn my reactors at midnight on an empty tray again and I'll pull your basement breaker myself."*

> ### 🫧 Mateo Delgado (H1 ECLSS & Water Engineer — *Oxygen, Breaths & The Airlock*)
> *"Hey—stop pacing and hyperventilating in my corridor, you're literally burning money. Every single kilogram of breathable oxygen in these three habs costs **`$11,876`**—**`57%`** is amortizing, launching, and insuring `13 tonnes` of electrolysis stacks, cryo tanks, and zeolite scrubbers, **`21%`** is Cal's **`$145`-a-kilowatt-hour** fission power splitting the water and scrubbing your CO₂, **`2%`** is the melted glacier water, and **`12%`** is my labor keeping you from suffocating. That works out to **`$10,250` a sol** just to keep your lungs moving—**`$415.65` an hour**, **`46 cents` a breath**! And don't even **think** about touching the manual override on the North airlock: a normal 90-percent scavenged EVA cycle still vents **`$8,584`** of gas. Hit the dumb blowdown valve and you just threw **`$85,837`**—five-point-eight crew-sols of breathing oxygen plus sixteen kilos of nitrogen—straight into the Arcadia dust!"*

> ### 💧 Mateo Delgado (H1 ECLSS — *When You Dump a 30 L Sump*)
> *"Did you seriously just flush a thirty-liter bench reservoir down my graywater drain because you drifted past pH 6.3?! Blended DI water out of my Rodwell and RO loop is **`$212.11` a liter**—**`46%`** drill-and-membrane hardware, **`33%`** Cal's electricity melting `-63 °C` glacial ice! You just dumped **`$6,363`** of water and **`$3,500`** of Hoagland stock—nearly **ten grand**—down a floor trap! Go talk to Ollie in H3 and fix your dosing rules before I put a flow restrictor on your lab tap."*

> ### 🥗 Dr. Samira Al-Mansoor (H1 Flight Surgeon — *Earth Pouches vs. Your Lab*)
> *"Meridian isn't ripping us off at the commissary—the math is just brutal. At **`$4,318` a kilogram** on Starship V3, once you pay for `20.8%` foil-pouch packaging tare, eight-percent spoilage, and `428 sols` of heated basement pantry space, a kilogram of dry Earth food costs **`$7,027`** at break-even, and a wet retort pouch runs **`$7,580`**. Factor in the Ship 5 cargo slot it steals for twenty-six months and the real shadow cost is **`$9,583` a kilogram**—nearly **`$9,750` a sol** per person just to stay fed. You'll never beat powdered calories on Day 1 at `$29,000` a kilo, so stop panicking. Stack three tiers, get Kwame's **`$6.46` Martian basalt wool** instead of those absurd **`$228` volume-taxed Earth rockwool plugs**, bring your crisp greens under **`$9,500` a kilo**, and my clinical wellness budget will buy every head you can harvest."*

> ### 💼 Meridian Site Services — Business Development Audio Memo (*Act I Reality Check*)
> *"Hello from Houston—noticed our H2 oxygen draw and wet-pouch commissary orders both dipped three weeks after TIST's agronomist landed. Cute. Look, we like TIST, and we're not trying to stop you—we just want you to stay solvent so you keep paying your **`$11,161`-a-sol** basement lease. If growing Mars food on nuclear power beat Starship freight out of the box, we'd have done it on Ship 2. We ran NASA BVAD and Ho et al. (2022) on a `20-tonne`, `$110-million` greenhouse module: even at optimistic margins, the payback was **`26.9` goddamn years**—negative NPV at eight-percent WACC. So go ahead: set your prices, meet the market clearing line at **`$7,027` to `$9,583` a kilo**, and show us you can beat it. Because if you actually knock mass off Ship 5's food manifest, we'll happily wire you a **`$2,676`-per-kilogram** freight rebate—we're trying to break even on Mars too."*
