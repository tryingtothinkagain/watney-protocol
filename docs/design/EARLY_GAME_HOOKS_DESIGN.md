# Early-Game Gameplay & Narrative Hooks Design (`Sol 1 → Sol 45`)

> **Status:** **DIRECTOR APPROVED & LOCKED (`D-032`, 2026-12-16)**  
> **Implementation Target:** Phase 1 Gameplay Economy, Dry-Seed Germination Milestone, Lab PC Inbox & Clickable Placeholder-NPC Interactions (Godot 4.8 locked through Alpha).  
> **Canonical Anchors:** `CREW_AND_OUTPOST_BIBLE.md` (v0.7 + `D-032` Executive-Suite Basements), `MARS_OUTPOST_COST_ACCOUNTING.md` (`Ax = b` solved utility rates), `D-023` (competent break-even capitalist Meridian), `D-031` (Option B Multi-Ship Fleet: `SHIP-04` fueling on Pad 1, `SHIP-05` Player Ship on Pad 2, 3 Wave 0 hulks in NW Precursor LZ).

---

## 1. Core Design Philosophy — Why You Care From Minute One

Watney Protocol's opening 45 sols convert a player from "operating an empty basement sandbox" into **fighting a real, deeply human Martian engineering and financial problem** using four interlocked stakes:

1. **The Visible Clock on Pad 1 (`D-031` Spatial Stakes):** Your failure mode isn't an abstract screen — it sits `180 m` north of Hab 2's airlock. Wave 1's dusty pioneer ship **`SHIP-04`** on Pad 1 `(+180, +300)` is already `~68%` full of locally synthesized methalox and will reach `1,200 t` for its **`2039-07-23` Earth return**. TIST funds a 60-sol commissioning runway; if your operating account bleeds out before `SHIP-06`'s manifest freeze, Meridian calmly cuts your basement breaker and assigns you a seat home on Pad 1.
2. **Dry-Seeds-Only & *"First Sprout on Mars"* (`D-032` Emotional Anchor):** Zero pre-sprouted transit trays from Earth. Every crop starts from **dry seeds** out of TIST's cold vault (`HYD-SED-01`), with realistic **per-slot biological germination variance** so one vigorous hero seed breaks through wet rockwool ahead of its neighbors around **Sol 3–4**, triggering an unforgettable historic outpost beat: ***the first living plant ever germinated on Mars***.
3. **The `$29,167/kg` COGS Dare & Sol 60 Shadow-Bill Cliff (`MARS_OUTPOST_COST_ACCOUNTING.md`):** On Sol 1, your Lab PC displays both your **live cash balance** (buffered by TIST commissioning milestones) AND a brutal **Shadow P&L Statement** showing what your unoptimized lettuce *actually* costs to grow on Mars (**`$29,167/kg`** cash-OpEx vs. Meridian's **`$7,027–$7,580/kg`** commissary pouch food and **`$9,583/kg`** true shadow cost!). On **Sol 60**, TIST's commissioning subsidy ends and the shadow bill becomes **real cash burn** (`$11,161/sol` lease + `$145.46/kWh` blended power / `$106.63/kWh` daytime ROSA TOU + `$212.11/L` DI water + `$227.70/plug` Earth rockwool!).
4. **First Crunch in 689 Sols (Human Stakes):** Hab 1's four Meridian pioneers (`Nadya, Cal, Mateo, Samira`) have eaten irradiated foil pouches for **689 sols**. Winning them over isn't flavor text — every single one of Block 1's **11 walking placeholder NPCs** sits in a real `D-032` basement lab and holds a concrete economic or engineering lever you need to break the **27-year ROI wall**!

---

## 2. Sol 1 → Sol 45 Progression & Narrative Beat Sheet

### Phase A — Touchdown, Meter Shock & Dry-Seed Seeding (`Sol 1 → Sol 3`)
- **Spatial Opening (`2037-12-17`, Sol 1):** Step off gleaming `SHIP-05` on Pad 2 `(+360, +300)`, pass Pad 1's dusty `SHIP-04` (LOX frost line creeping up its hull) and the 3 silent `2033` Wave 0 precursor hulks in the NW LZ, and descend into your double-width `~46 m²` **Executive Agronomy Suite (`H2 B-03+B-04`)**.
- **Lab PC First Boot:** Live utility meter ticking (`Lease: $11,161/sol · Blended Power: $145.46/kWh · Daytime ROSA TOU: $106.63/kWh · DI Water: $212.11/L`) + **Shadow COGS Banner** (`Current Unoptimized Lettuce Est: $29,167/kg · TIST Commissioning Subsidy Active Until Sol 60`) + **4 Unread Inbox Messages** (`Cal`, `Samira`, `Harlan`, `Meridian Billing`).
- **Immediate Dry-Seed Action (Sol 1–2):** Fill the 15-cell aerated germination tray with dry **Waldmann's Green Butterhead Lettuce** seeds from `HYD-SED-01`, mix baseline ½-strength Hoagland A/B, and notice **Harlan's Sol 3 transit curveball**: your backup EC/pH probe cable took a solder jolt during `SHIP-05` EDL (`+0.35 pH` drift) and your starter rockwool arrived one 30-pack light — immediately giving you a grounded reason to walk out of `H2 B-03+B-04` and click `E` on **Tessa (`H2 B-02`)** and **Ollie (`H3 B-02`)**!

### Phase B — *"First Sprout on Mars"* Historic Milestone (`Sol 3 → Sol 5`)
- **Mechanical Implementation (`hydro_sim.gd`):** Every germination cell rolls a deterministic per-slot vigor/emergence offset (`±0.4–0.9 sols` around nominal `3.5 sols`) — NO robotic synchronized pop-in! One hero cell unmistakably cracks its seed coat and lifts twin emerald cotyledons first (`~Sol 3.2–3.8`).
- **The Historic Beat:**
  - Lab PC logs a permanent milestone plaque: **`SOL 003 · 14:22 LMST — FIRST PLANT GERMINATED ON MARS (LACTUCA SATIVA, CELL #07)`**.
  - **TIST Grant Tranche #1 (`$50,000`)** clears automatically after Harlan's 14-minute light-delayed congratulatory email (*"Frame that timestamp. Now don't drown it."*).
  - **Crew Spillover Reaction:** Clicking `E` on nearby H2/H1/H3 NPCs over the next 2 sols triggers short, dry, genuinely moved reactions (Keiko asks to photograph the cotyledons; Kwame grins and drops by from `H2 N-01`; even Nadya mutters *"Okay, Texas. One leaf. Let's see if it survives Month One."*).

### Phase C — *"The `$227` Sponge & The Neighbor Loop"* (`Sol 6 → Sol 17`)
- **Economic Shock #1 (Volumetric Freight):** Checking your Lab PC consumables restock tab reveals a single sterile Earth rockwool plug costs **`$227.70`** (starship volumetric tariff at `70 kg/m³`!), and dumping one fouled `30 L` sump flushes **`$9,860`** (`$6,363` DI water + `~$3,500` Hoagland stock) down Mateo's drain.
- **Cross-Hab Trigger:** Clicking `E` on **Kwame (`H2 N-01`)** and **Mei (`H3 B-03+B-04` Kiln Hall)** opens the **In-Situ Martian Basalt Wool R&D Track** (`$227.70/plug → $6.46/plug`, with the player funding Mei's real `$106.63/kWh` daytime kiln electricity!). Clicking `E` on **Cal (`H1 B-01` NOC)** unlocks **Daytime ROSA TOU Photoperiod Scheduling (`08:00–17:00`, `-26.7%` power rate)**.

### Phase D — *"Who Eats First?"* First Harvest Dilemma (`Sol 18 → Sol 26`)
- Your first `~1.2 kg` batch of crisp Waldmann's Green butterhead hits harvest maturity — the **first fresh food grown on Mars in 689 sols**. Two competing offers hit your Lab PC:
  1. **Dr. Elena Reyes (`H3 N-01`, Aegis Risk Study):** Offers **`$12,000/kg` research buyout** for the full controlled batch (salivary-cortisol baseline across Hab 3) — maximizes cash ahead of the Sol 60 cliff.
  2. **Dr. Samira Al-Mansoor (`H1 N-01` Medbay) & Hab 1's Pioneers:** Ask you to split half the harvest at **cost (`$4,500/kg`)** for Friday dinner in Hab 1's Pioneer Lounge — breaking the Wave 1/Wave 2 "tourist" divide immediately (**Nadya** moves your fixed-height LED brackets to the front of her `H1 B-03+B-04` CNC queue; **Cal** shares his off-peak reactor load sheet!).

### Phase E — *"The First Real Bill & The `27-Year` Call"* (`Sol 28 → Sol 45 → Sol 60 Cliff`)
- **Sol 30 Shadow Statement:** Full 30-sol Meridian accounting printout (`~$335k` lease + metered kWh + DI water + consumables) shows unmistakably that **unoptimized Day-1 farming loses money (`$29,167/kg`)**.
- **Signature Audio/Inbox Dispatch (`CREW_AND_OUTPOST_BIBLE.md` §9 Scene 1 — Meridian BizDev):**
  > *"Wow — our oxygen consumption rates and our commissary pouch sales both ticked down three weeks after the Texas agronomist landed. Wonder what's going on over there? Look, I'm not mad, I'm actually curious. Do you know how competent you have to be to make a Martian outpost break even? If growing salad locally beat Starship lift, we'd have built a greenhouse on Wave 0. We ran NASA BVAD and Ho et al. (2022) — payback was **27 goddamn years**. So go ahead: set your price in the galley, find out where the market clears, and let's see if your lettuce survives Month Two without TIST propping up your meter. Sincerely — good luck."*
- **Act I → Act II Pivot:** Unlocks **Player-Set Galley Produce Pricing (`$/kg`)**, activates the countdown to the **Sol 60 Subsidy Cutoff**, and aligns every engineering upgrade (3-tier fixed-LED stacking with Nadya, daytime ROSA TOU with Cal, Martian basalt wool with Kwame/Mei/Tessa, compost salt recovery with Keiko, and phase-aware A/B doser firmware with Ollie) straight at beating `$9,583/kg` Earth shadow cost!

---

## 3. Clickable Placeholder-NPC Master Table (`E` Interact Hooks — All 11 Crew, `D-032` Bays)

Every walking placeholder NPC in `Hab1CrewRoutines` immediately becomes an interactive gameplay partner using their locked `D-032` basement bays:

| Hab | NPC | Locked `D-032` Bay | Early-Game Hook (`Sol 1–45`) | Concrete Mechanical Trade / Favor Unlocked |
|---|---|---|---|---|
| **H1** | **Nadya Koroleva** | `H1 B-03+B-04` Heavy Shop | Skeptical of Texas salad burning her reactor margin; dares you to deliver crunch before Sol 35 | Priority CNC fabrication of **Fixed-Height Stacked LED Brackets** (`3×` lower lease/kg!) |
| **H1** | **Callum "Cal" MacLeod** | `H1 B-01` Compact NOC | Blunt `$145.46/kWh` amortized power warning; yells if empty grow LEDs burn | Unlocks **Daytime ROSA TOU Photoperiod Scheduling (`$106.63/kWh`, `-26.7%`)** & load forecasts |
| **H1** | **Mateo Delgado** | `H1 B-02` ECLSS/Utilities | Tracks H2 CHX `95%` condensate return; yells exact `$6,363` water / `$8,584` airlock receipts | **95% CHX Water Rebate** tracking + Act II **CO₂ Scrubber Degradation Cash Bounty** |
| **H1** | **Dr. Samira Al-Mansoor** | `H1 N-01` Trauma Medbay | Quietly flags 689-sol pouch fatigue across H1's 4 veterans | **`$6,500/kg` Medical Nutrition Stipend** on verified clean first harvest + crew demand telemetry |
| **H2** | **Dr. Keiko Takahashi** | `H2 B-01` SynBio/DMM | Asks for pruned stems & root mats instead of autoclaved trash | **Compost Mineral-Tea Nutrient Recovery** (cuts purchased Earth Hoagland Part A/B burn!) |
| **H2** | **Dr. Tessa Lindholm** | `H2 B-02` Geochem Assay | Free baseline 50 mL ICP check for Harlan's drifted probe; then `$450` or 2 lettuce heads | **Exact 7-Ion ICP Diagnostics** + basalt-wool alkaline leachate certification + local `CaSO₄`/`MgSO₄` |
| **H2** | **Dr. Kwame Mensah** | `H2 N-01` Petrology/Core | Stunned by `$227.70` Earth rockwool plugs on a basalt planet | Prospects **high-plagioclase basalt + carbonate flux outcrops** for Mei's mineral wool |
| **H3** | **Dr. Elena Reyes** | `H3 N-01` Human Factors | Aegis Space Risk insurer study quantifying fresh greens vs. crew cortisol/error | **`$4,000/tranche` Biophilia & Produce ROI Research Stipends** + `$12,000/kg` Sol-20 trial buyout |
| **H3** | **Dr. Lukas Weber** | `H3 B-01` Geophys/Weather | Space-weather & dust-opacity (`τ`) alerts on Lab PC; first in line to buy potatoes | **48-hr SPE Solar Storm Alerts** & dust-`τ` ROSA drop warnings (Act II Storm Gauntlet!) |
| **H3** | **Owen "Ollie" Halvorsen** | `H3 B-02` Suits/Controls | 5-minute solder fix for Harlan's noisy probe harness | **v2.0 Phase-Aware Part A/B Doser Firmware** (stops tomato/potato salt lockups & `$9,860` dumps!) |
| **H3** | **Lin Mei-Hua ("Mei")** | `H3 B-03+B-04` Kiln Hall | Runs `1,350 °C` basalt-spinning crucible if player pays `$106/kWh` daytime kiln power | Manufactures **`$6.46/plug` Martian Basalt Rockwool** (`-97.2%` vs. `$227.70` Earth plugs!) |

---

## 4. Phase 1 Engineering Implementation Checklist (For Economy & NPC Interaction Devs)

1. **Dry-Seed Germination Variance (`hydro_sim.gd`):** Confirm zero pre-sprouted start state on Mars; add deterministic per-slot germination jitter (`±0.4–0.9 sols`) + emit `first_sprout_on_mars_achieved(sol, slot_id, crop_id)` signal on the very first emergence.
2. **Shadow-Bill & Sol-60 Cliff Ledger (`hydro_sim.gd` + Lab PC UI):** Track real amortized daily costs (`$11,161/sol` lease, `$145.46/$106.63` kWh, `$212.11/L` DI water, `$227.70` Earth plug replacement), display live `$/kg` COGS against `$7,027` commissary / `$9,583` shadow benchmarks, apply TIST commissioning coverage through **Sol 59**, and switch to live operating burn on **Sol 60**.
3. **Lab PC Inbox & Triggered Dispatches:** Deliver timed Sol 1 (`Cal`), Sol 2 (`Samira`), Sol 3 (`Harlan`), Sol 3–4 (`First Sprout Milestone`), Sol 20 (`Who Eats First?` choice), and Sol 32 (`Meridian BizDev — "27 goddamn years"`) dispatches via clean data-driven JSON/GDScript table.
4. **Placeholder-NPC `E` Interaction Raycast (`Hab1CrewRoutines` + FP Player):** Add `interactable` metadata/collider on all 11 existing placeholder NPC bodies opening a crisp, lightweight dialogue/favor card keyed by `(crew_id, story_phase, harvest_count)` — zero animation/face-rig blocking required!
