# Phase A observation contract (one lettuce NFT bench)

**Date:** 2026-11-01
**Author:** S10 science consultant
**Status:** Player-visible contract only. Code, JSON, tests, brief, catalog, `research/README.md`, `sim/`, `game/`, `docs/art/`, `docs/decisions/`, `docs/ROADMAP.md`, and `docs/TASKS.md` were not edited. Tomato stays closed. RUE was not retuned.
**Model:** `0.1.0-phase-a`
**Authority:** brief §14.2 item 8; brief §16 integration sequence (lettuce phenotype, then lettuce gameplay inspector, then tomato); roadmap D-005; D-009 harvest claims; D-014 tomato closed; `sim/watney_sim/experiment.py` `LIMITATIONS`; `sim/watney_sim/types.py` `PlantState`; `sim/tools/export_service_bay.py` `_frame` / `_appearance`; `sim/watney_sim/units.py` `co2_ppm`.

This note ratifies the observation object engineering will implement in the same pass. It is the lettuce inspector contract, not a second growth model and not a tomato object.

---

## Two objects (D-005)

Phase A/B expose **debug truth** and a **separate observation object**. Until sensors exist, every player-visible number is a **perfect copy** of the matching kernel value: no noise, no lag, no calibration error. Perfect copy does not mean the player sees the whole kernel. Observation is a subset. Debug truth stays on a separate access path (brief §14.2 item 8), even in this noiseless prototype.

Debug truth for this bench is `PlantState`, `NftRig`, the ledger snapshot, `PlantDelta`, and `HarvestProduct`. `PhenotypeView` is a third object: derived appearance for rendering (D5). It is not the inspector and it is not this contract.

The brief §16 sequence after the lettuce kernel is: attach lettuce phenotype → **lettuce gameplay inspector** → add DWC/tomato. D-014 keeps tomato closed, so this contract stops at one lettuce NFT bench. Wave 4’s D12 six-plant API can reuse these keys. It must not wait on tomato to exist.

---

## Limitations sentence (verbatim)

Copy `watney_sim.experiment.LIMITATIONS` as the `limitations` string. Do not retype it. Do not drop the en-dash in `N–Fe`. The sentence, copied from `sim/watney_sim/experiment.py`:

> This build conserves water, carbon, and elemental N–Fe under a carbohydrate (CH2O) identity with minerals as moles beside structural mass; pH is a labeled nitrate/acid drift that does not change availability, electrical conductivity is unavailable until a sourced ion formula exists, and a harvest is not oven-dry weight, fresh-head weight, dietary protein, fertilizer-salt mass, or cabin oxygen yield of real lettuce.

That is also D-009’s player-facing sentence. It belongs on the observation envelope once (inspector banner, about line, or document root), not as a paraphrased tooltip. Electrical conductivity has **no field**. Do not invent an EC number.

---

## Player-visible fields (only these)

Python / JSON keys are snake_case. A Godot adapter may camelCase on the wire; it must not add science fields. Habitat clock, not a Martian sol (`docs/PHASE_A_CONTRACT.md` §4). Floats on the object are the kernel values. UI rounding is display only.

### Envelope (one NFT bench)

| Key | Type | Source (perfect copy) | Player words |
| --- | --- | --- | --- |
| `limitations` | str | `watney_sim.experiment.LIMITATIONS` | The sentence above, unchanged |
| `hour` | int | completed hours, `t_s // 3600` | Hour of the habitat clock |
| `day` | float | `hour / 24.0` | Same clock as a day fraction |
| `ph` | float | `NftRig.ph` | Tank pH. **Labeled nitrate/acid drift. It does not change uptake.** |
| `water_L` | float | tank litres from ledger water | Tank water, litres |
| `condensate_L` | float | condensate litres from `atm.condensate_kg` | Recovered transpiration, litres. Not returned to the tank unless a later command moves it. |
| `pump_on` | bool | `NftRig.pump_on` | Circulation on or off |
| `co2_ppm` | float | `watney_sim.units.co2_ppm(...)` | Cabin CO2, ppm |
| `plants` | list | one record per plant, sorted by `plant_id` | The three heads on this bench |

**`water_L`.** Ledger water is kilograms on `sol.{system_id}.water_kg`. Convert with the existing NFT helper, do not treat kg as a second unit:

```text
water_L = water_kg / density_kg_per_L
```

`density_kg_per_L` is 1.0 on the production solution (class `approximation`). `_volume_L` in `sim/watney_sim/grow/nft.py` is that division. Export currently prints the kilogram number as `waterL`; on this bench the numbers match because density is 1.0.

**`condensate_L`.** `atm.condensate_kg` is recovered transpiration. Display litres at 1.0 kg L⁻¹ (same approximation). Do not call condensate “yield,” “humidity,” or tank water.

**`co2_ppm`.** `sim/watney_sim/units.py` is frozen. Import `co2_ppm`. Do not edit that file. Do not retype the ideal-gas formula. Call it the same way the stepper and the live bay already do:

```text
from watney_sim.units import co2_ppm

co2_ppm(
    ledger.get("atm.co2_mol"),
    rig.pressure_Pa,
    rig.air_volume_m3,
    rig.temp_C,
)
```

`NftRig.temp_C` is the air temperature `EnvironmentState` already uses. Raw `atm.co2_mol` is not a player field.

### Per plant

| Key | Type | Source (perfect copy) | Player words |
| --- | --- | --- | --- |
| `plant_id` | str | `PlantState.plant_id` | Identity (`lettuce-1`, …) |
| `stage` | str | display map below | Developmental label |
| `alive` | bool | `PlantState.alive` | Alive or dead |
| `fresh_g` | float | `(leaf_kg + root_kg + stem_kg + water_kg) * 1000` | Model fresh grams. **Not oven-dry yield. Not a harvested head.** |
| `structural_kg` | float | `plant_structural_kg(plant)` = leaf+root+stem | CH2O-equivalent structural mass |
| `stress_hours` | float | `PlantState.stress_hours` | Hours of water or nutrient stress. Never falls. |
| `permanent_leaf_damage_fraction` | float | `PlantState.permanent_leaf_damage_fraction` | Permanent leaf damage, 0 to 1. Persists after the pump returns. |

**Display `stage`.** Internal `PlantState.stage` stays on debug truth (`germinating`, `vegetative`, `harvestable`, `senescent`). The player sees the labels already used by `export_service_bay._appearance`. If `alive` is false, the display is `Dead` even when thermal time is still vegetative.

| `PlantState.stage` | Display `stage` |
| --- | --- |
| `germinating` | Sprouting |
| `vegetative` | Growing |
| `harvestable` | Ready to cut |
| `senescent` | Aging |
| (any, and `alive` is false) | Dead |

Those five strings are the only player stage vocabulary for this bench. Do not print degree-hours.

**`fresh_g`.** Same formula as `experiment._plant_record` and the export `massG` numerator:

```text
fresh_g = (plant.leaf_kg + plant.root_kg + plant.stem_kg + plant.water_kg) * 1000.0
```

That is CH2O-equivalent structure plus modeled turgor water, in grams. Element moles are not in the sum. Tissue water is a constant turgor ratio, not a measured dry-down. **Do not call `fresh_g` oven-dry yield, dry mass, a Cornell 150 g head, dietary protein, fertilizer-salt mass, or cabin oxygen.** D-009 forbids those harvest claims; D-014 already says fresh mass is not the BPC 6–8 g m⁻² day⁻¹ comparison. `structural_kg` is the conservation mass. It is also not 70 °C oven-dry (ash sits beside structure).

---

## pH caption (required words)

Show `ph` as a number. Next to it, or in the limitations line that already covers it, the inspector must say that **pH is a labeled nitrate/acid drift and does not change uptake**.

Do **not** say pH blocks nutrients, controls availability, precipitates phosphorus, burns roots, or explains chlorosis. Cornell’s handbook treats pH 5.6–6.0 as an availability control. This model does not. The update is still

```text
ph += ph_rise_per_mol_N * nitrogen_uptake_mol
ph -= ph_drop_per_mol_H * acid_H_mol
```

clamped to (0, 14). D3 does not read pH. Provenance: production 30-day bench pH 5.8 → 9.05 with `nutrient_multiplier` 1.0. A “pH HIGH” warning is an operator hint, not a growth law. D-014’s withdrawal condition still includes “pH still labeled honestly.”

---

## What the player is not told

`PlantState` also holds `cultivar_id`, `trait_seed`, `thermal_time_deg_h`, organ masses as separate kilograms, `element_mol` for N–Fe, and `trait_multipliers`. The ledger names every pool (`sol.bench.N_mol`, `plant.lettuce-1.leaf_kg`, `atm.co2_mol`, `harvest.*`). Cultivar JSON holds `rue_kg_structural_per_mol_par` and `extinction_k`. None of that is player-visible.

Those quantities stay off the observation object because they are not bench instruments on this phase: tissue moles and organ-by-organ element splits are wet chemistry the module does not ship; trait multipliers, RUE, and extinction *k* are genotype and canopy coefficients, not meter readings; thermal time is the hidden phenology clock, already summarized as display stage; ledger account names are bookkeeping; raw CO2 moles are unreadable without cabin *P*, *V*, and *T*, which is why `co2_ppm` exists. Brief §2.6 says the player is not omniscient. D-005’s perfect copy is a noiseless copy of the **measurements**, not a dump of debug truth. Showing moles as “nutrients” would fake the EC sensor D-009 left unavailable. Showing RUE would invite a silent retune. Showing harvest `element_mol` as protein, salt mass, or crew oxygen would violate D-009.

Also not player-visible, because they are not in the list above: `cultivar_id`, `trait_seed`, organ-by-organ `leaf_kg` / `root_kg` / `stem_kg`, tissue `water_kg` as its own field, `par_mol_m2_s`, photoperiod, dissolved O2, solution temperature, `o2_mol`, harvest pools, `PhenotypeView` chlorosis / wilt / tip-burn / leaf counts, and any tomato or DWC key.

---

## Existing exporters are not this object

`experiment._sample` is a headless science record: it already includes `co2_mol`, `o2_mol`, `solution_element_mol`, harvest kilograms, `leaf_kg`, `trait_seed`, and internal stage. Keep it for tests and notebooks. Do not ship that dict as the inspector.

`export_service_bay._frame` / `_appearance` mix tank telemetry with phenotype (`massG`, `leafCount`, `chlorosis`, `wilt`). The live bay adds `co2ppm`, `harvestedG`, `wasteG`, `lightsOn`. Those remain presentation adapters. The observation object is the list in this note, nothing else.

Harvest, when a later inspector command exists, still reports structural mass, water, and elemental content (roadmap D-007) and still is not oven-dry weight, fresh-head weight, dietary protein, fertilizer-salt mass, or cabin oxygen yield (D-009). Harvest product is **not** a field on this observation object.

---

## D-014 stays

Tomato stays closed. Structural yield on the production bench is 2.35 g m⁻² day⁻¹ against the sourced 6–8 band. pH drift does not change uptake. Editing RUE in place does not withdraw D-014. This contract does not open tomato, does not add DWC, does not retune RUE, *k*, SLA, footprint, or starting mass, and does not change the CH2O identity.

---

## What engineering implements in the same pass

A derived observation object for **one lettuce NFT bench** with the keys in this note, filled as a perfect copy, with `LIMITATIONS` copied from `experiment.py` and `co2_ppm` imported from frozen `units.py`. Debug truth remains a separate path. The lettuce gameplay inspector reads observation, not `PlantState`. Phenotype continues to derive from `PlantState` / `PhenotypeView` and does not become a nutrient readout. No tomato.
