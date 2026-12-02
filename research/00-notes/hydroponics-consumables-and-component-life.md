# Hydroponics consumables and component life

Extracted for Watney-Protocol systems-engineering. Every number has a source file in this library. **Do not drop these into code without the caveat.**

Reference architecture (Wheeler 2020 TM): NASA Biomass Production Chamber, recirculating **NFT**, 20 m² on four stacked shelves, 64 trapezoidal **plastic trays** (0.31 m² each), **one pump + one reservoir per shelf** outside the chamber, gravity return (works in Mars g). Nutrient: modified ½ Hoagland/Arnon. Control: EC **1.2 dS m⁻¹**, pH **5.8**, acid **0.4 M HNO₃**. CO₂ 1000–1200 ppm in the light. Leakage ~5–10% vol/day with doors closed.

---

## 1. What actually gets consumed

### 1.1 Water (recirculating NFT — makeup is transpiration + leaks + dump)

Wheeler 2020, Table 2 text (typical canopy-average over a crop cycle):

| Crop | Water use | Class |
| --- | --- | --- |
| Lettuce | ~**2 L m⁻² d⁻¹** | NASA-design-value |
| Wheat, soybean | ~**5 L m⁻² d⁻¹** | NASA-design-value |

BVAD 2022 Table 4-91 transpiration (kg H₂O m⁻² d⁻¹) is higher at peak canopy: wheat 11.79 (high), soybean 4.70 typical, potato 4.00, lettuce ~2.10. Use Wheeler cycle-averages for logistics; use BVAD peak for cooling-coil sizing.

BVAD 2022 Table 4-93, hydroponic **water L / g dry biomass** (Wheeler 1999):

| Crop | L / g dw |
| --- | --- |
| Soybean | 0.32 |
| Wheat | 0.15 |
| Potato | 0.13 |
| Lettuce | 0.34 |

In a closed habitat most of this water is recovered from humidity condensate (BPC: condensate through ion-exchange, then back to reservoirs). **Imported water** is only the leak, dump, and biomass-bound fraction. Do not charge the player the full transpiration as lost mass.

### 1.2 Nutrient stock and acid

Wheeler 2020 Table 2:

| | Lettuce | Wheat |
| --- | --- | --- |
| Cations (K, Ca, Mg) | <20 mmol m⁻² d⁻¹ | ~60 mmol m⁻² d⁻¹ |
| Acid (H⁺ as HNO₃) | 6 mmol m⁻² d⁻¹ | >40 mmol m⁻² d⁻¹ |

Nitrate-only N makes pH **rise**; acid is a real consumable. Acid use and nutrient use scale nearly linearly with PAR and biomass (Wheeler et al. 1999, cited in the TM).

BVAD 2022 Table 4-93:

| Crop | Stock L / g dw | Acid g acid / g dw (as 0.4 M HNO₃; 63.013 g mol⁻¹) |
| --- | --- | --- |
| Soybean | 0.026 | 0.0548 |
| Wheat | 0.021 | 0.0744 |
| Potato | 0.022 | 0.0428 |
| Lettuce | 0.034 | 0.0618 |

**Fertilizer salt, whole diet:** **90–100 kg fertilizer salt per crew-member per year** if plants supply all dietary calories (BVAD 2022 citing Lunn et al. 2017). **>50% recoverable** from inedible biomass (Strayer et al. 2002, cited in BVAD). Nutrient solution is often **dumped on a schedule** because Na and B accumulate (BVAD; K-State MF1169). Lunn 2024 (npj Microgravity, this library) is the current nitrogen-accountancy paper.

BVAD Tables 4-94 / 4-95 give initial vs replenishment ionic composition (meq L⁻¹). Nitrogen arrives in **both** stock and HNO₃.

### 1.3 Lighting hours (the best-documented hardware consumable)

| Item | Value | Source | Class |
| --- | --- | --- | --- |
| LED operating life | **>50,000 h** | Wheeler 2020 TM, lighting section | NASA-design-value (qualitative “high quality LEDs”) |
| HPS lamp life | **20–24 × 10³ h** | BVAD 2022 Table 4-87 | NASA-design-value |
| HPS ballast life | **88 × 10³ h** | BVAD 2022 Table 4-87 | NASA-design-value |
| Lamp change-out | 0.03 CM-h | BVAD 2022 Table 4-87 | NASA-design-value |
| PGC logistics, HPS-era | 3.81 kg m⁻² y⁻¹ (lamps 0.57 + ballasts 3.24) | BVAD 2022 Table 4-88 | NASA-design-value; **not updated for LEDs** |
| PGC ESM (HPS-era) | 101.5 kg m⁻², 1.03 m³ m⁻², 2.6 kW m⁻², 13.1 CM-h m⁻² y⁻¹ | BVAD 2022 Table 4-88 | NASA-design-value; lamps/ballasts dominate |

BPC lighting hardware: **96 × 400 W** HPS and/or metal-halide, dimmable (Wheeler 2020). Nelson & Bugbee 2014 µmol J⁻¹ cited in BVAD: HPS 1.70, LED 1.66, fluorescent 0.95 (those LED numbers are already dated).

**Sim implication:** LED arrays fail slowly (L90), HPS fails as discrete lamps. BVAD resupply mass is pessimistic for a LED farm; using it without a note will over-tax the player on lamp mass.

### 1.4 Biomass / area (for sizing the farm, not a consumable)

Wheeler 2020 dry-mass productivities (g m⁻² d⁻¹): wheat 23–40, soybean 10–16, lettuce 6–8, potato 22–33, tomato 13–20.

RUE (g mol⁻¹ PAR): wheat 0.59, soybean 0.43, lettuce 0.46, potato 0.64, tomato 0.51. Lettuce nursery-then-transplant can raise RUE 0.46 → 0.80.

Life-support area at ~40 mol m⁻² d⁻¹ PAR: **~20–25 m² O₂ for one human**, **~50 m² for 2500 kcal**. Lunar Palace 1: 69 m² supported 100% air+water and 55% food for 3 people (Fu et al. 2016, cited in TM).

---

## 2. Component lifetimes — what we know and what we do not

NASA BPC papers describe **architecture** (trays, pumps, reservoirs) and **operating setpoints**. They do **not** publish MTBF for the plastic trays or the circulating pumps. Treat the following as an evidence stack, not a single table.

### 2.1 Plastic troughs / trays / bags

| Claim | Life | Source | Class | Mars relevance |
| --- | --- | --- | --- | --- |
| BPC trapezoidal plastic trays | Operated 1988–2000 (chamber life, not tray MTBF) | Wheeler 2020 | measured-system, **not** a tray life | Interior, no UV, closed atmosphere, acidified nutrient |
| UV-resistant PE grow bags | **~2 years**; two tomato crops/year | K-State MF1169 | extension-practice | UV is a greenhouse problem. Inside a habitat, photo-oxidation is weaker; chemical attack (HNO₃, salts, biofilm, mechanical flex) remains |
| NFT channel liners | Black or white-on-black PE film, or PVC pipe | K-State MF1169 | extension-practice | Film liners are **consumable**; rigid PVC/HDPE channels are capital |
| Commercial HDPE NFT “10–50 years with UV package” | Vendor catalogs (not in this library) | vendor-claim | **WANTED**; do not use as CORE |

**Working sim default (flag as gap-filled):**

- Rigid interior NFT channels / BPC-style trays: **capital**, replace on damage, crack, or biofilm-sanitation failure — not on a 2-year clock.
- PE film liners and grow bags: **2-year** replacement if used.
- Exterior or greenhouse-tunnel channels under Martian UV (if the player builds a poorly shielded greenhouse): treat as bags, not as 50-year HDPE.

### 2.2 Pumps

| Claim | Life | Source | Class |
| --- | --- | --- | --- |
| BPC: 1 circulating pump per 5 m² shelf | No MTBF published | Wheeler 2020 | architecture only |
| Pump-off on a hot day → rapid wilt and death | Minutes-to-hours (NFT has almost no root-zone buffer) | K-State MF1169 | extension-practice; **design this failure mode** |
| ISS OGS pump ORU | MADS **189,433 h** vs flight **35,000 h** | Jones 2019 Table 2 | analog, different fluid |
| ISS UPA FCPA (fluids/pump) | MADS **22,759 h** vs flight **1,000 h** | Jones 2019 Table 3 | analog; dirty, precipitating fluid — closer to neglected nutrient loop |
| ISS UPA PCPA | MADS 59,221 h vs flight **3,000 h** | Jones 2019 Table 3 | analog |

Jones 2019 lesson: catalog MTBF is often **optimistic**. Flight (or dirty-fluid) life can be **5–20× shorter**. Common-cause failures, infant mortality, and “unknown unknowns” are not fixed by stacking identical spares.

**Working sim default (flag as analog):**

- Clean nutrient magnetic-drive pump, well-maintained: start near **3–5 years continuous** (~30,000–45,000 h), with a wide prior, not a delta-function.
- Neglected loop (precipitates, low pH, no inlet screen, dry-run): collapse toward **10³ h** (UPA FCPA analog).
- NFT dry-root: if flow stops, plants in that loop enter a **minutes-to-hours** kill timer. This is a gameplay-critical failure mode and is well attested.

### 2.3 Sensors (pH, EC, DO)

Not tabulated in BPC TM or BVAD as replacement mass. Earth hydroponics practice (not in a peer-reviewed NASA table here):

- Glass pH electrodes: typically **1–2.5 years** wet service, plus frequent calibration. Junctions clog in dirty NFT.
- EC probes last longer than pH; still foul.
- DO probes: membranes/electrolyte are consumables.

Jones 2019 H₂ sensor ORU: 57,803 h estimated vs **2,600 h** flight — sensors are often the first thing to lie.

**Working sim default:** pH probes as a **scheduled consumable** (~1–2 y) plus calibration drift as hidden state (brief: player is not omniscient). EC slower. Do not invent a NASA TM citation for this.

### 2.4 Tubing, filters, ion-exchange, wicks

- BPC germinated on **white nylon (Nitex) wicks** specifically “to minimize any consumables such as rockwool or peat cubes” (Wheeler 2020). Wicks are still a small consumable.
- Condensate recycled through **ion-exchange columns** (Wheeler 2020). IX resin is a real consumable; BVAD food/water chapters cover beds more than the plant chapter.
- Peristaltic tubing for acid/stock dosing: wear item, not in these PDFs. **WANTED.**
- K-State: closed NFT must be **dumped periodically** (Na, B, pathogens). Dump is a nutrient-and-water consumable event.

### 2.5 Lighting hardware (again, as a component)

LED >50,000 h (Wheeler 2020) is the right **order of magnitude** for a modern farm. HPS 20–24 kh lamps + 88 kh ballasts (BVAD 4-87) if the player is stuck with legacy lighting. BPC also had two 40 kW fans (~400 m³ min⁻¹) and two 52 kW chillers — habitat HVAC, not NFT, but they are the power and cooling that make the farm possible.

---

## 3. Reliability modeling rules (from Jones / Lange / BVAD)

1. **Spares-only reliability is an upper bound** (Jones 2019). Identical cold spares do not cover design errors, manufacturing lots, or environment.
2. Failure rate λ = duty-cycle / MTBF (BVAD reliability notes). NFT pumps are high duty-cycle (often 24/7).
3. ISS experience: estimated MTBF used for sparing produced **5–1000×** too-low failure probability when flight MTBFs were substituted (Jones 2019, OGS and UPA examples).
4. Common-cause: one bad nutrient dump, one power dropout, one clogged manifold can kill **all** channels on a loop. Redundant pumps on **one** manifold still share the manifold.
5. Infant mortality is real for “new untried systems” (Jones 2019 citing Jones 2016). Early-game hydroponics should fail more than a mature, tested loop.

These are **CORE** to the brief: physics and hardware create difficulty; a negative experiment is a valid result.

---

## 4. Suggested parameter provenance tags for code

| Parameter | Starter value | Tag |
| --- | --- | --- |
| NFT architecture | 5 m² / pump+reservoir, gravity return | `Wheeler_2020` NASA-design-value |
| EC setpoint | 1.2 dS m⁻¹ | `Wheeler_2020` |
| pH setpoint | 5.8 | `Wheeler_2020` |
| Acid | 0.4 M HNO₃ | `Wheeler_2020` |
| Lettuce water | 2 L m⁻² d⁻¹ cycle-avg | `Wheeler_2020` Table 2 |
| Wheat water | 5 L m⁻² d⁻¹ cycle-avg | `Wheeler_2020` Table 2 |
| Fertilizer salt | 90–100 kg CM⁻¹ y⁻¹ full diet | `BVAD_2022` citing Lunn 2017 |
| Recycle from inedible | >50% | `BVAD_2022` citing Strayer 2002 |
| LED L70/L90 | 50,000 h | `Wheeler_2020` NASA-design-value |
| HPS lamp | 22,000 h | `BVAD_2022` Table 4-87 |
| PGC ESM | 101.5 kg m⁻² (HPS-era) | `BVAD_2022` Table 4-88; **LED-update needed** |
| PE bag / film liner | 2 y | `KState_MF1169` extension-practice |
| Rigid interior trough | capital / damage | **gap** |
| Pump MTBF (clean) | ~3×10⁴ h, wide prior | **analog** Jones 2019 OGS pump flight |
| Pump MTBF (dirty) | ~10³ h | **analog** Jones 2019 UPA FCPA flight |
| NFT dry-out kill | minutes–hours | `KState_MF1169` |
| pH probe | 1–2 y + calibration drift | **gap** (practice, not NASA table) |

---

## 5. What to gather next (hardware only)

- LED-updated plant-growth-chamber ESM (BVAD 4-88 is HPS).
- Magnetic-drive / diaphragm pump life in nitrate + acid nutrient service.
- HDPE/PP NFT channel chemical compatibility with 0.4 M HNO₃ dosing and biofilm sanitation (bleach, H₂O₂, heat).
- pH/EC/DO probe replacement intervals from CEA facilities (Kennedy BPC logs, EDEN ISS, Lunar Palace) if they exist as data, not vendor slides.
- Peristaltic tube change interval for acid/stock.
- Ion-exchange resin mass per kg condensate.
- Massa VEG-01 / APH hardware papers (WANTED: Open Agriculture 2017).
