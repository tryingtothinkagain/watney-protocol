# Lettuce science baseline (E1)

**Ticket:** E1  
**Decision:** D-010 (Alpha teaching crop = lettuce)  
**Species:** *Lactuca sativa*  
**Named BPC cultivar:** Waldmann’s Green (Wheeler 2020)  
**Draft params:** `game/data/cultivars/lettuce.json`  
**Model draft:** `0.1.0-e1`  
**Status:** draft for B5 (no crop simulation code in this ticket)

This note is the provenance file. The JSON is the machine copy. If they disagree, **this note wins**.

## Scope

- Pressurized habitat bench / NFT (Earth-normal cabin air), **not** open Martian atmosphere.
- One composite teaching cultivar for Alpha. Carbon, water, spacing, and harvest timing lean on NASA BPC Waldmann’s Green; cardinal temperatures, SLA, and tissue targets pull in Cornell CEA / peer-reviewed leaf-lettuce ranges.
- **Out of scope here:** Godot plant art, full crop stepper (B5), tomato or any second crop (B6), habitat aesthetics.

## Provenance tags (A5 legend still open)

Until A5 lands a formal legend, E1 uses these four tags on every coefficient:

| Tag | Meaning in this pack |
| --- | --- |
| `measured` | Published experimental or chamber operating value used as stated (no unit conversion that changes meaning). |
| `fitted` | Derived by arithmetic or thermal-time conversion from measured/published numbers for this model’s units. |
| `assumed` | Extension practice or crop-physiology coefficient applied to lettuce without a lettuce-specific measurement in this library. |
| `placeholder` | Honest gap: no usable number in `research/`; value is a labeled stand-in with a sensitivity band. |

Phase A research notes used a finer class set (`NASA-design-value`, `peer-reviewed`, `extension-practice`, `approximation`, `gap`). Mapping for this pack: NASA/peer values → `measured` when used as-stated, conversions → `fitted`, extension/approximation → `assumed`, gaps → `placeholder`.

## Habitat boundary

Reference architecture: NASA Biomass Production Chamber (BPC) — closed atmosphere, recirculating NFT, Earth g (Wheeler 2020). Light-period CO₂ 1000 or 1200 ppm, O₂ ~21 kPa, RH 65–75%, air 0.2–1.5 m s⁻¹, lettuce air temperature **23 °C**. There is **no** hypobaric, low-g, or 96% CO₂ Mars-atmosphere physiology in these params.

## Sources (library first)

Primary PDFs / notes in this repo:

- Wheeler, R. M. (2020). *NASA’s Contributions to Vertical Farming*. NASA/TM-20205008832 — `research/01-hydroponics-systems-engineering/`
- Cornell CEA *Hydroponic Lettuce Handbook* — same folder
- Working extracts: `research/00-notes/phase-a-lettuce-physiology.md`, `phase-a-lettuce-bpc-comparison.md`, `phase-a-provenance.md`, `phase-a-nft-solution-chemistry.md`, `hydroponics-consumables-and-component-life.md`

Where a working extract disagrees with Wheeler 2020 PDF, **the PDF wins**.

## Benchmark numbers (context for B5)

| Quantity | Value | Tag | Source |
| --- | ---: | --- | --- |
| Dry productivity (BPC typical) | 6.2 g m⁻² d⁻¹ (band 6–8) | measured | Wheeler 2020 p. 9 / Table 2 |
| Best RUE (planted area, direct-seeded) | 0.46 g total DM mol⁻¹ PAR | measured | Wheeler 2020 p. 10 |
| Spacing | 19.2 plants m⁻² → 0.052083 m² plant⁻¹ | measured | Wheeler 2020 |
| Cycle | 28–30 d harvest at 23 °C | measured | Wheeler 2020 |
| Canopy water use | 2.1 L m⁻² d⁻¹ cycle average | measured | Wheeler 2020 Table 2 |
| Daily PAR (BPC) | ~17.3 mol m⁻² d⁻¹ (16/8 @ ~300 µmol m⁻² s⁻¹) | measured | Wheeler 2020 |

**Do not use** the nursery-then-transplant RUE **0.80 g mol⁻¹** with a fixed BPC footprint from emergence.

A prior Phase A hourly kernel under-yielded (~2.35 g m⁻² d⁻¹ structural on a 30-day bench vs 6–8 dry). That is a **model-assembly** issue for B5 (incomplete cover + incident-area RUE interpretation), not a reason to invent a new RUE here. E1 ships the sourced coefficients; B5 owns the interception hypothesis.

## Conversions used in the JSON

### RUE → kg structural per mol intercepted PAR

`0.46 g mol⁻¹ = 0.00046 kg mol⁻¹`. Structural mass is CH₂O-equivalent. NASA MEC biomass carbon fraction for lettuce is 0.40; pure CH₂O is ~0.400 C, so CH₂O-equivalent ≈ reported dry mass. Tag: **fitted** (measured RUE, identity assumption). Sensitivity if ash is extra: ~0.00035–0.00055.

### Transpiration → kg m⁻²_leaf h⁻¹ kPa⁻¹

Cycle-average 2.1 kg m⁻² d⁻¹ at ~0.84 kPa VPD (23 °C, 70% RH) → ~0.104 kg m⁻²_ground h⁻¹ kPa⁻¹. Cycle-mean LAI ~2 → **0.05** per leaf area. Tag: **fitted**. Sensitivity 0.03–0.08.

### Tissue %DM → mol kg⁻¹ structural

Midpoints (hydroponic leaf): N 4.5%, P 0.60%, K 6.0%, Ca 1.10%, Mg 0.40%, S 0.30%, Fe 100 mg kg⁻¹. Elemental minerals ≈ 0.129 kg per kg total DM → structural fraction ≈ 0.871. Convert with standard molar masses. Tags: **fitted** from **measured** sufficiency midpoints.

### Thermal time

`deg_h = max(0, T − t_base) × dt_h` on the habitat clock.

- Emergence **1000** °C·h (~2.2 d at 23 °C) — **fitted**
- Harvestable **13200** °C·h (~29 d at 23 °C, BPC 28–30 d) — **fitted** from measured cycle
- Senescent **19200** °C·h (~42 d; bolting proxy) — **placeholder**

## Parameter table

Every key in `game/data/cultivars/lettuce.json` → `parameters`.

| Key | Value | Unit | Provenance | Source / caveat |
| --- | ---: | --- | --- | --- |
| t_base_C | 4.0 | degC | assumed | Common lettuce GDD base; not measured in BPC |
| t_opt_low_C | 20.0 | degC | measured | Carotti 2021 / Cornell CEA band |
| t_opt_high_C | 24.0 | degC | measured | Same; BPC ran 23 °C |
| t_max_C | 36.0 | degC | assumed | Zero-growth not measured; Carotti still grew at 32 °C |
| germination_deg_h | 1000 | degC-h | fitted | Cornell day-2 radicle; Wheeler 3-day cover |
| harvestable_deg_h | 13200 | degC-h | fitted | Wheeler 28–30 d at 23 °C |
| senescent_deg_h | 19200 | degC-h | placeholder | No timed BPC senescence; ~42 d bolting proxy |
| rue_kg_structural_per_mol_par | 0.00046 | kg/mol | fitted | Wheeler 0.46 g mol⁻¹ as CH₂O mass |
| sla_m2_per_kg_leaf | 40.0 | m2/kg | measured | Carotti 2021 ~300 µmol m⁻² s⁻¹ |
| extinction_k | 0.9 | 1 | measured | Van Henten 1994 |
| footprint_m2 | 0.052083 | m2 | measured | 19.2 plants m⁻² |
| co2_km_ppm | 400 | ppm | assumed | C3 half-saturation order |
| co2_ref_ppm | 1100 | ppm | measured | Wheeler 1000 or 1200 ppm light |
| co2_mult_cap | 1.3 | 1 | assumed | Cap vs runaway CO₂ boost |
| growth_resp_fraction | 0.25 | 1 | assumed | Penning de Vries / SUCROS band |
| maintenance_kg_per_kg_per_hour | 0.001 | 1/h | assumed | Van Henten-scale @ 23 °C, no Q10 |
| turgor_water_kg_per_structural_kg | 25.0 | kg/kg | assumed | ~4% DM (Cornell / Carotti band) |
| transpiration_kg_per_m2_per_hour_per_kPa | 0.05 | kg/m2/h/kPa | fitted | Wheeler canopy water → leaf/VPD |
| do_min_mg_L | 4.0 | mg/L | assumed | Cornell production threshold |
| do_stress_uptake_factor | 0.4 | 1 | placeholder | No uptake-vs-DO curve in library |
| target_N_mol_per_kg | 3.69 | mol/kg | fitted | 4.5% DM → structural |
| target_P_mol_per_kg | 0.222 | mol/kg | fitted | 0.60% DM |
| target_K_mol_per_kg | 1.76 | mol/kg | fitted | 6.0% DM |
| target_Ca_mol_per_kg | 0.315 | mol/kg | fitted | 1.10% DM |
| target_Mg_mol_per_kg | 0.189 | mol/kg | fitted | 0.40% DM |
| target_S_mol_per_kg | 0.107 | mol/kg | fitted | 0.30% DM |
| target_Fe_mol_per_kg | 0.00206 | mol/kg | fitted | 100 mg kg⁻¹ DM |
| critical_tissue_ratio | 0.7 | 1 | assumed | ~70% of adequate |
| stress_hours_for_permanent_damage | 8.0 | h | placeholder | NFT dry-out order of hours |
| damage_fraction_per_stress_hour | 0.06 | 1/h | placeholder | ~1 d severe stress → damage 1 |
| water_stress_below_fraction | 0.5 | 1 | placeholder | No sourced wilt fraction |
| edible_leaf_structural_fraction | 0.95 | 1 | fitted | Wheeler HI ~0.93; leaf-only harvest |
| trait_rue_cv | 0.10 | 1 | placeholder | No within-lot RUE CV |
| trait_sla_cv | 0.10 | 1 | placeholder | No within-lot SLA CV |
| trait_transpiration_cv | 0.10 | 1 | placeholder | No within-lot transpiration CV |
| initial_structural_kg | 1.0e-6 | kg | assumed | ~1 mg seedling |
| initial_leaf_fraction | 0.90 | 1 | assumed | Constant allocation |
| initial_root_fraction | 0.07 | 1 | assumed | Wheeler inedible share order |
| initial_stem_fraction | 0.03 | 1 | placeholder | Rosette until bolt; fractions sum to 1 |

Ladder checks: `4 < 20 ≤ 24 < 36`; `1000 < 13200 < 19200`; leaf+root+stem = 1.

## Three levers that most move harvest mass

1. `rue_kg_structural_per_mol_par` — scales every lit hour.
2. `sla_m2_per_kg_leaf` — early LAI / interception while cover is open.
3. `harvestable_deg_h` with the temperature ladder — harvest is a thermal gate, not a mass gate.

## NFT solution (context only)

BPC modified ½-strength Hoagland / Arnon (nitrate-only): 7.5 mM N, 0.5 mM P, 3.0 mM K, 2.5 mM Ca, 1.0 mM Mg, 1.0 mM S, 60 µM Fe; pH 5.8; EC setpoint 1.2 dS m⁻¹. Detail: `research/00-notes/phase-a-nft-solution-chemistry.md`. Not shipped as crop-model JSON in E1; B2/B3 may consume it later.

## Explicit non-claims

- Not Farquhar–von Caemmerer–Berry, not SUCROS, not NASA MEC.
- Tipburn, ethylene, photoperiod genetics, and Q10 maintenance are not represented.
- Fresh head mass is not a conserved state; tissue water uses `turgor_water_kg_per_structural_kg`.
- No director crop choice remains: lettuce is locked (D-010).

## Handoff to B5

Wire the hourly (or agreed) crop stepper to this JSON. Prefer intercepted-PAR RUE with an explicit canopy cover model so a closed canopy under BPC light can approach the 6–8 g m⁻² d⁻¹ dry band. Do not silently retune `rue_kg_structural_per_mol_par` to hide incomplete cover.
