# Design Note — Act II Duckweed (*Lemna minor* / *Wolffia globosa*) Greywater Biofilter

**Status:** Backlog Design Note (`Act II` / Post-Alpha or Late-Alpha Expansion — **no 3D models or code yet!**)  
**Owner:** Lead Mission Architecture & Science (`docs/design/DUCKWEED_GREYWATER_NOTE.md`)  
**Science Basis:** NASA MSFC / Space Lab Technologies **POND** (*Phytoremediation Operated Nutrient Depletion*), ESA **MELiSSA**, NASA **BVAD Rev2** (`Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf`, Tables 4-21 to 4-24, pp. 87–91), `docs/science/CONSTRUCTION_POWER_AND_GREYWATER_MATH.md` §3, `docs/science/OUTPOST_UNIT_ECONOMICS.csv`.

---

## 1. Concept & Why It Fits Watney Protocol

Across Hab 1–3, our 12 crew generate **`~255 L/sol`** of shower, handwash, laundry, and dishwashing **greywater** (`OUTPOST_UNIT_ECONOMICS.csv` L14; `BVAD` Table 4-21 scaled for comfort showers). Straight mechanical reverse osmosis (H1's RO loop) suffers severe organic/soap biofilm fouling on raw greywater, capping water recovery around `~87–90%` (`~25–33 L/sol` lost to brine) and burning through finite Earth-shipped RO cartridges.

In **Act II**, the player can install and operate a **3-Tier Stacked Duckweed (*Lemna minor* / rootless *Wolffia globosa*) Greywater Biofilter Rack** upstream of Mateo's UV/RO polisher. Proven in NASA's **POND** research to slash downstream water-loop biofilm fouling by **up to 97%** (`measured`), the raceway turns crew shower water into:
1. **Rescued potable water** (pushing RO recovery from `~88%` to `~96%`, saving **`12–23 L/sol`** of `$275/L` fresh Rodwell make-up water),
2. **3×–4× longer RO cartridge life** (critical during the 26-month Ship 5 resupply gap), and
3. **`~36 g dry/sol` (`~12.6 g protein/sol`)** of fast-growing, N-rich biomass for **Keiko's regolith-compost reactor** (or, once certified clean by **Dr. Samira**, autoclaved *Wolffia* "green caviar" high-protein food supplement).

---

## 2. Plumbing Architecture & Physical Mechanism

> **Hard Safety Rule:** Existing **potable water accumulators (`HAB-MEP-01`) NEVER hold raw greywater.** Strict physical segregation and an air-gap prevent cross-contamination. Blackwater / urine remains strictly routed to Mateo's H1 Vacuum Urine Processor Assembly (UPA), NOT open plant raceways.

```text
[H1–H3 Showers, Sinks, Laundry, Dishwash — 255 L/sol]
        │
        ▼
[Dedicated Unpressurized Greywater Surge Tank — 400 L]
        │  (strictly isolated from potable accumulators)
        ▼
[Mechanical Lint / Hair Screen + Foam Trap + GAC Surfactant Filter]
        │  (strips residual soap micelles before plant contact)
        ▼
[Player 3-Tier Stacked Duckweed Raceway Rack — 640 L, 3.8 m², 25 cm depth]
        │  • HRT = 2.5 sols | Low-PPFD LEDs: 3 × 110 W = 330 W
        │  • Strips dissolved urea (36 mg/L), NH4+ (17 mg/L), PO4, organics
        │  • Cuts downstream biofilm load by up to 97% (NASA POND)
        ▼
[5 µm Particulate Screen] ──► [Mateo's H1 UV-C Sterilizer + RO Polish] ──► [Potable Tank (~245 L/sol)]
                                                │
                                                └──► [~10 L/sol NaCl Brine Bleed → Brine Processor]
```

### Physical Sizing (`fitted` for 12 Crew, `255 L/sol`)
* **Footprint:** **`1.6 m × 0.9 m` (`1.44 m²` net / `1.85 m²` gross)** — a single 3-tier vertical rack (`3 × 1.27 m² = 3.8 m²` water surface area, `25 cm` tray depth = `~640 L` active volume + overflow headroom). Fits cleanly along one wall in H2 Utilities/Lab or H1 Water Reclamation!
* **Daily Nitrogen Load (`BVAD` Tables 4-23/24):** `~15 mg TN/L × 255 L/sol = 3.82 g N/sol` → matched cleanly by duckweed uptake (`~1.0 g N/m²/sol × 3.8 m²`).
* **Power Draw:** `330 W` low-PPFD LEDs + `20 W` mag-drive recirculation pumps + `15 W` UV/sensors + `30%` cabin dehumidification/HVAC = **`~8.0–8.4 kWh/sol`** (`~350 W` continuous equivalent).

---

## 3. Gameplay Loop & Real-World Failure Modes

The system is intentionally **low-chore (`~10 min/sol` avg)** with **high-leverage engineering failure modes** grounded in NASA BVAD chemistry:

1. **Routine Harvest (`Every 2–3 Sols`):** *Wolffia* / *Lemna* doubles every `1.5–3 sols`. Player skims `~30–40%` of the floating mat (`~70–110 g dry` per harvest).
   * **Failure Mode — Canopy Choke / Anoxia:** If neglected for `> 5 sols`, the mat stacks multi-layer thick, blocks light to lower fronds, and turns the bottom of the tray **anaerobic** (rotten-egg `H₂S` odor, DO crash, ammonia spike → Mateo trips bypass valve back to raw RO).
2. **The Surfactant / Soap Kill-Switch (Quest Unlock with Samira & Mateo!):**
   * Per **NASA BVAD Tables 4-23 & 4-24 (pp. 90–91 `measured`)**, standard ISS cleanser (*sodium coconut acid-N-methyl taurate*) hits **`450 mg/L` (`47.6%` of contaminants)** in shower water and **`639 mg/L` (`62.8%`)** in handwash water. Above `~50–100 mg/L`, anionic surfactants dissolve frond waxes, break surface tension (sinking the duckweed!), and whip into foam cascades.
   * **Pre-Requisite Quest:** Before commissioning the biofilter, the player must coordinate with **Dr. Samira (Flight Surgeon)** and **Mateo (ECLSS)** to switch the crew's hygiene stock to **biodegradable, low-surfactant, boron-free potassium-castile / enzymatic soap** AND maintain the upstream **GAC carbon cartridge** (`6 kg/yr`).
   * **Failure Mode — Crew Soap Spike / Exhausted GAC:** If someone dumps unauthorized industrial degreaser/detergent down a sink or the player forgets to swap a saturated GAC cartridge, surfactant breaks through → foam alarm + rapid frond yellowing/sinking!
3. **Salinity (`NaCl`) Creep (`BVAD` `160–213 mg/L` Sweat Salt):**
   * Duckweed strips N/P/organics but **cannot desalinate `NaCl`**. If Mateo's downstream RO brine bleed (`~10 L/sol`) is throttled too tight, tray EC climbs above `2.5–3.0 mS/cm` and stalls growth. Teaches the exact boundary between bioregenerative polishing and physico-chemical desalination!
4. **Biosecurity & Biomass Routing (Samira's Gate):**
   * **Tier 1 (Default):** Skimmed biomass goes straight into **Keiko's Lab A Compost / Regolith Bioreactor** (`~2.1 g N/sol` recycled back into local fertilizer!).
   * **Tier 2 (Certified Food Upgrade):** Once GAC + plant-safe soap + `14 sols` of clean microbial swabs pass Samira's audit, player can **autoclave/blanch (`HYD-AUT-01`)** harvested *Wolffia* into an edible high-protein green puree (`35%` crude protein, `~36 g dry/sol` = `~13 g protein/sol`) for commissary credit!

---

## 4. Exact Unit Economics & Pricing (`OUTPOST_UNIT_ECONOMICS.csv` Grounded)

### 4.1 Hardware Manifest & Landed CapEx (`Ship 5` Marginal Freight = `$4,317.84/kg`)

| Component (Earth-Shipped Modular Kit) | Mass (`kg`) | Earth Buy (`USD`) | Ship 5 Freight (`USD`) | Landed Cost (`USD`) | Provenance |
|---|---:|---:|---:|---:|---|
| 3-Tier Stacked Aluminum/HDPE Raceway Rack (`3.8 m²`, `640 L`) | `42.0` | `$28,000` | `$181,349` | `$209,349` | `assumed` *(optional H1 ISRU trays cut ~30 kg)* |
| Dedicated Unpressurized Greywater Surge Tank (`400 L`) + Lint Screen | `14.0` | `$12,000` | `$60,450` | `$72,450` | `assumed` |
| GAC Surfactant Pre-Filter Housing + `12 kg` Carbon Cartridges (2-yr) | `18.0` | `$9,000` | `$77,721` | `$86,721` | `assumed` |
| Low-PPFD Horticultural LED Bars (`3 × 110 W = 330 W`) + Drivers | `9.0` | `$8,000` | `$38,861` | `$46,861` | `fitted` (`hydro_sim.gd`) |
| `2×` Mag-Drive Pumps (`20 W`) + Float/Level Valves | `6.5` | `$9,500` | `$28,066` | `$37,566` | `fitted` (`MANIFEST.csv`) |
| Inline EC/pH/DO/Turbidity Manifold + `5 µm` Pre-UV Screen | `5.5` | `$14,000` | `$23,748` | `$37,748` | `assumed` |
| Starter Sterile *Wolffia globosa* / *Lemna minor* Slants + Skimmer | `3.0` | `$4,500` | `$12,954` | `$17,454` | `assumed` |
| **TOTAL MODULAR KIT** *(Manifest-Ready for Ship 5!)* | **`98.0 kg`** | **`$85,000`** | **`$423,148`** | **`$508,148`** | `fitted` (`FRT-MASS-100T`) |

*Amortized Capital Cost:* Over a 5-year service life (`8%` WACC, `CRF = 0.2505/yr`, `355.5 sols/yr`) = **`$358.00 / sol`**. *(If Nadya/Kwame 3D-print the trays/surge tank shell in-situ from local HDPE/lavacrete, Earth kit drops to `~56 kg` / `~$310,000` landed.)*

### 4.2 Daily Operating Cost vs. Outpost Value Created (`USD / Sol`)

| Line Item | Daily Quantity | Rate (`OUTPOST_UNIT_ECONOMICS.csv`) | **Daily Cost / Value (`USD/sol`)** | Notes |
|---|---:|---:|---:|---|
| **Direct Electricity (Daytime TOU)** | `8.40 kWh/sol` | `$106.63 / kWh` (`UTIL-ELEC-TOU`) | **`−$895.71 / sol`** | `−$850.93/sol` @ 16 h photoperiod; **`−$1,221.83/sol`** @ Blended `$145.46/kWh` |
| **GAC Carbon Consumable** | `0.017 kg/sol` (`6 kg/yr`) | `$4,317.84 / kg` (`FRT-MASS-100T`) | **`−$72.87 / sol`** | Absorbs residual hygiene organics/surfactants |
| **Direct Cash OpEx Subtotal** | — | — | **`−$968.58 / sol`** *(TOU)* | **`−$1,294.70 / sol`** *(Blended)* |
| *Allocated Pressurized Floor Lease* | `1.85 m² gross` | `$398.61 / m²-sol` (`UTIL-HAB-LEASE`) | *`−$737.43 / sol`* | *Sunk if placed inside player's existing H2 lease* |
| *Amortized Hardware CapEx (5 yr)* | `$508,148` | `CRF 0.2505 / 355.5` | *`−$358.00 / sol`* | *Full Cost Ex-Labor = `$2,064/sol` (TOU)* |
| **VALUE 1 — Rescued Water (vs. Brine Loss)** | **`18.0 L/sol`** *(range `12–23 L`)* | `$275.29 / L` (`UTIL-WTR-FRESH`) | **`+$4,955.22 / sol`** | Range: `+$3,303/sol` (`12 L`) to `+$6,332/sol` (`23 L`)! *(Full `245 L/sol` loop handles `$52k–$67k/sol` of water)* |
| **VALUE 2 — RO Cartridge Life Extension (3×–4×)** | `~9 kg/yr` RO modules saved | `FRT-MASS-100T` + Mateo ops | **`+$125.00 / sol`** | NASA POND 97% biofilm reduction |
| **VALUE 3 — Harvested Biomass (`36 g dry/sol`)** | `0.036 kg dry/sol` | Compost N (`$115`) / Food (`$253`) | **`+$115.00 to +$253.00 / sol`** | Tier 1 compost N-recycling → Tier 2 certified *Wolffia* protein (`FOOD-COMM-DRY`) |
| **TOTAL OUTPOST VALUE CREATED (Baseline `18 L/sol`)** | — | — | **`+$5,195 to +$5,333 / sol`** | — |
| **NET CASH BENEFIT TO OUTPOST (TOU)** | — | — | **`+$4,227 to +$4,365 / sol`** | **Simple Cash Payback on `$508k` Kit = `~120 sols` (4 months)!** |

### 4.3 Recommended Player-Facing Pricing (Meridian / Mateo ECLSS Contract)
Following **D-023** (zero gouging; 50/50 split of verified outpost resource savings between Meridian and the player's lab account):
* **Equipment Requisition Price (Player Buy-In / Grant):** **`$85,000`** Earth hardware (or **`$150,000`–`$250,000`** subsidized Act II Meridian ECLSS Co-Op Grant; full unsubsidized Ship 5 landed cost is `$508,148`).
* **Player Daily Operating Bill:** Player pays their own metered **`$896–$1,222/sol` electricity** + **`$73/sol` GAC cartridges** (creating a real incentive to run the `330 W` LEDs on **Daytime TOU**!).
* **Meridian Greywater Bio-Polishing Rebate (Mateo's Metered Credit):** **`$140 / L` rescued above Mateo's 88% mechanical-RO baseline** (~50% of `$275.29/L` fresh Rodwell savings) + **`$65/sol` RO-longevity bonus** → at baseline `18 L/sol` rescued, pays the player **`~$2,585 / sol`**, netting **`+$1,616 / sol` steady Act II profit** (plus biomass compost or `$125–$250/sol` *Wolffia* food credits)!
* **Penalty on Failure:** If the tray crashes (soap spike or anaerobic mat), Mateo's bypass solenoid trips automatically to raw RO — **rebate drops to `$0/sol`** while the player still eats electricity + `$2,000` inoculum/restart cleanup until water quality returns to spec!

---

## 5. Manifest & Governance Reminder
Per `docs/AGENT_GUIDE.md` Rule #10: **Do NOT add `HYD-DUCK-01` to `docs/MANIFEST.csv` until this ticket is promoted out of backlog into active implementation** (likely assigned to **Ship 5 — `2039-10-08` launch / `2040-06-14` arrival**, or partial Ship 4 spare stowage if pulled earlier).
