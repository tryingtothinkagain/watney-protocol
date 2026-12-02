# Phase A provenance review (P2)

**Date:** 2026-11-01
**Author:** P2 science reviewer
**Status:** Review only. JSON, Python, brief, and catalog were not edited.
**Model:** `0.1.0-phase-a`
**Scope:** Go / no-go for starting dwarf tomato (Wave 3). Not a go/no-go for continuing lettuce.

This note counts provenance classes on the two production JSON files, quotes the NASA BPC lettuce productivity already in the physiology note, reports a 30-day production-bench measurement of this tree, and records whether pH changes nutrient uptake. It does not retune RUE or any other coefficient.

---

## Class counts

Counted by a one-off Python snippet over every `parameters` entry (`value` / `unit` / `source` / `class`). Classes listed with zero are absent, not omitted. No `unvalidated-fixture` in production data.

### `sim/data/cultivars/lettuce.json` — 39 parameters

| Class | Count |
| --- | ---: |
| measured | 0 |
| NASA-design-value | 3 |
| peer-reviewed | 11 |
| extension-practice | 4 |
| vendor-claim | 0 |
| gap | 9 |
| approximation | 12 |

NASA-design-value: `harvestable_deg_h`, `footprint_m2`, `co2_ref_ppm`.

Peer-reviewed: `t_opt_low_C`, `t_opt_high_C`, `sla_m2_per_kg_leaf`, `extinction_k`, and the seven `target_*_mol_per_kg` keys.

Extension-practice: `t_base_C`, `turgor_water_kg_per_structural_kg`, `do_min_mg_L`, `initial_structural_kg`.

Gap: `senescent_deg_h`, `do_stress_uptake_factor`, `stress_hours_for_permanent_damage`, `damage_fraction_per_stress_hour`, `water_stress_below_fraction`, `trait_rue_cv`, `trait_sla_cv`, `trait_transpiration_cv`, `initial_stem_fraction`.

Approximation: `t_max_C`, `germination_deg_h`, `rue_kg_structural_per_mol_par`, `co2_km_ppm`, `co2_mult_cap`, `growth_resp_fraction`, `maintenance_kg_per_kg_per_hour`, `transpiration_kg_per_m2_per_hour_per_kPa`, `critical_tissue_ratio`, `edible_leaf_structural_fraction`, `initial_leaf_fraction`, `initial_root_fraction`.

### `sim/data/solutions/half_hoagland.json` — 15 parameters

| Class | Count |
| --- | ---: |
| measured | 0 |
| NASA-design-value | 10 |
| peer-reviewed | 0 |
| extension-practice | 1 |
| vendor-claim | 0 |
| gap | 2 |
| approximation | 2 |

NASA-design-value: `initial_temp_C`, `initial_ph`, the seven `conc_*_mol_per_L` keys, `acid_N_mol_per_mol_H`.

Extension-practice: `initial_dissolved_o2_mg_L`.

Gap: `ph_rise_per_mol_N`, `ph_drop_per_mol_H`.

Approximation: `initial_volume_L`, `density_kg_per_L`.

Combined: 54 parameters; measured 0, NASA-design-value 13, peer-reviewed 11, extension-practice 5, vendor-claim 0, gap 11, approximation 14.

RUE is `approximation` in the JSON and in the physiology note (Wheeler 0.46 g total DM mol⁻¹ PAR set equal to CH2O mass via MEC BCF 0.40). It is not a `NASA-design-value` in the machine copy.

---

## BPC productivity the model is compared to

From `research/00-notes/phase-a-lettuce-physiology.md`, PDF-vs-extract table:

> Lettuce productivity | 6–8 g m⁻² d⁻¹ | p. 9 and Table 2: **6.2** typical, range 6–8 | context only

That is Wheeler 2020 NASA/TM-20205008832. The hydroponics extract in this library names the same 6–8 band as **dry-mass** productivity. This review uses that cited band. It does not invent a new target. Structural kilograms in this model are CH2O-equivalent, not oven-dry mass; the physiology note already says MEC BCF 0.40 makes CH2O-equivalent numerically equal to reported dry mass. Fresh mass (structure + tissue water) is reported separately and is **not** the comparison.

Band for the tomato decision: **6–8 g m⁻² d⁻¹ dry**, typical **6.2**.

---

## Production bench (this tree)

Command from the repo root:

```
py -3 -m unittest discover -s sim/tests -t sim -p test_bench.py -v
```

Result: `Ran 4 tests in 0.391s` then `OK`.

| Test | Result |
| --- | --- |
| `test_dark_day_does_not_gain_structural_mass` | ok |
| `test_lit_day_conserves_and_grows` | ok |
| `test_pump_off_adds_stress_without_element_uptake` | ok |
| `test_thirty_day_crop_stays_closed` | ok |

The 30-day test asserts conservation at `1e-9` (D-009 crop-length residual), non-negative ledger, structural gain, and pH in (0, 14). It does not assert a yield.

End-of-crop masses were computed with a temp script that imported the same way `test_bench.py` does: `create_plant`, `build_rig`, `step_nft`, 30×24 hours, PAR `3.0e-4` mol m⁻² s⁻¹, seeds 1, 2, 3, cabin `co2_mol=5.0`, `o2_mol=400.0`, `pressure_Pa=101325.0`, `air_volume_m3=50.0`, `relative_humidity=0.70`. The script was deleted.

### End of crop

| Quantity | Value |
| --- | --- |
| Hours | 720 |
| Final pH | 9.046 (opened 5.8) |
| Solution water | 7.283 kg (opened 10.0 kg) |
| Condensate | 2.435 kg |
| Tissue water, three plants | 0.275 kg |
| Structural mass, three plants | 0.011001 kg (11.001 g) |
| Elemental mineral mass | 0.001630 kg |
| Structure + tissue water | 0.2860 kg (286.0 g) |
| Cabin CO2 | 4.634 mol (opened 5.0; ~2252 ppm from ~2430) |
| Tank N | 0.0344 mol remaining of 0.075 |
| Stage | `harvestable` on all three; damage 0; `nutrient_multiplier` 1.0 |
| Thermal time | 14680 °C·h (harvestable gate 13200) |

Per plant, structural kg / tissue water kg / RUE trait:

- lettuce-1 (seed 1): 0.002978 kg, 0.07445 kg, rue 0.927
- lettuce-2 (seed 2): 0.005375 kg, 0.1344 kg, rue 1.091
- lettuce-3 (seed 3): 0.002647 kg, 0.06618 kg, rue 0.948

### Arithmetic to g m⁻² d⁻¹

Footprint lives at `sim/data/cultivars/lettuce.json` → `parameters.footprint_m2.value` = **0.052083 m²** (class `NASA-design-value`; Wheeler 2020, six plants per 0.31 m² tray = 19.2 plants m⁻²; 1/19.2).

```
area = 3 × 0.052083 m² = 0.156249 m²
days = 30
structural_g = 0.011000521248121264 kg × 1000 = 11.000521248121265 g
structural rate = 11.000521248121265 g / 0.156249 m² / 30 d
                 = 2.347 g m⁻² d⁻¹
```

Fresh grams (structure + tissue water, the same sum `experiment.py` stores as `fresh_g`):

```
fresh_g = 0.2860135524511529 kg × 1000 = 286.014 g
fresh rate = 286.014 g / 0.156249 m² / 30 d
           = 61.0 g m⁻² d⁻¹
```

Do not call 61 g m⁻² d⁻¹ a dry yield. Adding elemental minerals to structure gives 12.63 g total, or 2.70 g m⁻² d⁻¹, still outside the band.

| Basis | Model | BPC (Wheeler 2020 p. 9 / Table 2) |
| --- | ---: | --- |
| Structural (CH2O-equivalent) | 2.35 g m⁻² d⁻¹ | 6.2 typical, 6–8 dry |
| Factor vs 6.2 | 2.35 / 6.2 = 0.379 | under-yields by **2.6×** |
| Factor vs band floor 6 | 2.35 / 6 = 0.391 | under-yields by **2.6×** |
| Fresh (structure + water) | 61.0 g m⁻² d⁻¹ | not the comparison |

The structural rate is **not** inside 6–8 g m⁻² d⁻¹.

The bench is already generous versus BPC lighting: PAR 300 µmol m⁻² s⁻¹ for 24 h (25.92 mol m⁻² d⁻¹) rather than BPC 16/8 (17.3 mol m⁻² d⁻¹). Cabin CO2 starts near 2430 ppm, above `co2_ref_ppm` 1100. Temperature 23 °C is on the 20–24 °C plateau. Tank N is not exhausted (`nutrient_multiplier` still 1.0). The gap is the assembled hourly model (intercepted-PAR RUE, 0.25 growth respiration, 0.001 h⁻¹ maintenance, 1 mg seedlings on a fixed BPC footprint, incomplete cover), not a dark or starved run.

---

## Does pH change nutrient uptake?

**No.**

`watney_sim.plant.lettuce.nutrient_multiplier` uses only tissue mol / structural kg versus `target_*` and `critical_tissue_ratio`. `lettuce.py` does not read `ph`. `ReservoirView.ph` is filled by the rig and ignored by the stepper. NFT pH is a labeled nitrate/acid drift:

```
ph += ph_rise_per_mol_N * nitrogen_uptake_mol
ph -= ph_drop_per_mol_H * acid_H_mol
```

clamped 0–14 (`nft.py` `_credit_tank` / `dose`). D-009: “pH is a labeled nitrate/acid drift that does not change availability.” This 30-day run had no acid dose. pH rose 5.8 → 9.05 while `nutrient_multiplier` stayed 1.0. A solution at pH 9 is outside the Cornell 5.6–6.0 lettuce band and does not slow this model.

No new pH coefficients are proposed.

---

## Gaps and approximations that mattered to the tomato decision

| Item | Class | Why it mattered |
| --- | --- | --- |
| `rue_kg_structural_per_mol_par` = 0.00046 | approximation | Wheeler 0.46 g total DM per mol PAR on **planted area** is applied to **intercepted** PAR. Incomplete cover is counted twice if the NASA figure is incident-area RUE. Not retuned here. |
| `growth_resp_fraction` 0.25, `maintenance_kg_per_kg_per_hour` 0.001 | approximation | Take 25% of gross and ~2.4% of standing mass per day. |
| `initial_structural_kg` 1e-6 | extension-practice | Direct-seeded milligram seedling on a 0.052083 m² BPC cell. |
| `trait_*_cv` 0.10 | gap | Seeds 1–3 spread structural mass 2.65–5.38 g. Mean still far below the band. |
| `ph_rise_per_mol_N` 80, no volume, no buffer | gap | Drove pH to 9.05. Does not feed back to uptake. |
| `initial_volume_L` 10 L, no replenishment | approximation | N remaining; not the yield limiter on this run. |
| CH2O identity vs oven-dry / fresh head | approximation (D-009) | Comparison uses structural vs dry band; fresh grams are labeled fresh. |
| 24 h PAR in `test_bench.py` | protocol, not a JSON class | More daily photons than BPC 16/8; does not close the gap. |

EC remains unavailable. That is honest and is not a tomato-open argument.

---

## Brief §14.3 coverage (input for D7; D7 tests not written here)

Crop 1 lettuce bullets only, plus the shared headless/save bullets. Tomato fruit-order is listed so D7 does not pretend it is done.

| §14.3 bullet | Covered by existing tests? | Named tests |
| --- | --- | --- |
| Same inputs/seed/model version, two headless runs agree | Yes, 48-hour experiment JSON, not a 30-day crop | `tests.test_experiment.ExperimentTests.test_same_arguments_match_json`; trait re-roll `tests.test_lettuce.LettuceTests.test_trait_seeds_differ_and_match` |
| Zero light / no biomass from nothing | Yes | `tests.test_bench.ProductionBenchTests.test_dark_day_does_not_gain_structural_mass`; `tests.test_experiment.ExperimentTests.test_zero_par_does_not_increase_structural`; `tests.test_lettuce.LettuceTests.test_zero_par_zero_maintenance_near_zero_delta`; `tests.test_lettuce.LettuceTests.test_zero_par_with_maintenance_respires`; `tests.test_kernel.KernelTests.test_rejects_biomass_without_carbon`; `tests.test_lettuce.LettuceTests.test_co2_cap_does_not_exceed_atmosphere` |
| Nutrient consumption decreases inventory and increases plant content or modeled losses | Partial | Tank→plant transfer: `tests.test_nft.NftTests.test_element_sums_unchanged_without_dose`. Zero tissue and tank: `tests.test_lettuce.LettuceTests.test_zero_nutrients_no_positive_growth`. Pump-off blocks uptake: `tests.test_bench.ProductionBenchTests.test_pump_off_adds_stress_without_element_uptake`; `tests.test_experiment.ExperimentTests.test_pump_off_hour_zero_no_element_uptake`. No production-file assertion that a lit crop draws tank N down into tissue. |
| Water use/recovery; no unaccounted reservoir refill | Yes | `tests.test_nft.NftTests.test_water_identity_after_no_dose_step`; `tests.test_nft.NftTests.test_negative_water_fixed_returns_to_solution`; `tests.test_bench.ProductionBenchTests.test_thirty_day_crop_stays_closed`; `tests.test_lettuce.LettuceTests.test_pump_off_blocks_uptake_and_transpiration` |
| Two differing genotypes under a **stress** treatment, different response curves | No | `test_seed_changes_final_fresh_mass` and `test_trait_seeds_differ_and_match` differ traits or unstressed fresh mass. No stress-curve pair. |
| Bad conditions → visible change; permanent damage persists after restore | Partial | State persists: `tests.test_lettuce.LettuceTests.test_permanent_damage_and_stress_never_decrease`. Visible phenotype is D5 mock JSON, not driven by this kernel. |
| Lettuce harvest window without a fruiting submodel | Partial | Fixture stages: `tests.test_lettuce.LettuceTests.test_stage_from_thermal_time`. Harvest split: `tests.test_lettuce.LettuceTests.test_harvest_conserves`. This 30-day production run reached `harvestable`; `test_thirty_day_crop_stays_closed` does not assert stage or harvest. |
| After tomato: fruit does not ripen before initiation | No | Tomato is closed. |
| Save/load preserves plant ID, cultivar/traits, organs, reservoir, seed, future evolution | No | Scenario envelope: `tests.test_scenario.ScenarioTests.test_round_trip_preserves_extra_nested_key`. Experiment JSON dump: `tests.test_experiment.ExperimentTests.test_write_experiment_round_trips`. Neither is a mid-crop plant/reservoir save that continues. D-009: harvest thermal-time/damage need a tolerance after JSON. |
| Headless test, no Godot viewport | Yes | Entire `sim/tests` suite, including `test_bench.py` and `test_experiment.py`. |
| Responsive accelerated sim, reports performance | No | 30-day bench returned in 0.391 s here; no test asserts it. |

---

## Tomato decision

NO-GO: tomato science stays closed.

Evidence:

1. Structural productivity on the production 30-day bench is **2.35 g m⁻² d⁻¹**. The sourced NASA BPC band in the physiology note is **6–8 g m⁻² d⁻¹** dry, typical **6.2** (Wheeler 2020 p. 9 and Table 2). The model is outside that band. It under-yields by a factor of **2.6** versus 6.2 and by a factor of **2.6** versus the 6 g m⁻² d⁻¹ floor. Fresh structure+water (61 g m⁻² d⁻¹) is not a dry yield and is not used to open tomato.
2. pH is not an availability model. The same run drifted **5.8 → 9.05** with `nutrient_multiplier` still 1.0. D-009 already labels that drift as non-gating. S3: do not let tomato treat pH or a fake EC as precipitation, Ca availability, or “solution strength” without a sourced ion model.

What would change this to GO (written limit, not a secret RUE retune):

- A measured structural rate **inside 6–8 g m⁻² d⁻¹** on this production protocol (same footprint, production JSON, 30 days), from a documented sourced change to the comparison or to the model, **or** a written, sourced revision of the BPC comparison that the structural rate then satisfies.
- pH remaining a labeled nitrate/acid drift that does not change uptake, **or** a sourced availability/ion model if tomato work needs pH to matter.

Do not open Wave 3 by editing `rue_kg_structural_per_mol_par` in place. Lettuce acceptance (D7, S4) may continue; this note is input to S4, not a substitute for it. Conservation on the 30-day crop at `1e-9` is not the blocker.
