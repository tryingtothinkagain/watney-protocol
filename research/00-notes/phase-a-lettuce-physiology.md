# Phase A lettuce physiology

Sourced parameters for `sim/data/cultivars/lettuce.json`. Cultivar id `phase-a-lettuce`, species *Lactuca sativa*, schema `watney.cultivar.v0`, model `0.1.0-phase-a`, status `mixed`.

This note is the provenance file. The JSON is the machine copy. If they disagree, this note is what was intended.

## Habitat

These numbers are for a **pressurized habitat bench**, not open Martian air. The reference architecture is NASA’s Biomass Production Chamber (BPC): closed atmosphere, recirculating NFT, Earth g, gravity return that would still work in Mars g (Wheeler 2020, pp. 6–8). Light-period CO2 was 1000 or 1200 ppm, O2 near 21 kPa, RH 65–75%, air velocity 0.2–1.5 m s⁻¹. Phase A air temperature and humidity are setpoints; the plant still transpires into cabin air and condensate is recovered. There is no hypobaric, low-g, or 96% CO2 Mars-atmosphere physiology in this file.

The cultivar is a **composite**, not a single seed lot. Carbon, water, spacing, and harvest time come from BPC Waldmann’s Green. Cardinal temperatures, SLA, DO, and dry-matter content come from Cornell CEA bibb/leaf work (Ostinata, Vivaldi) and from Carotti et al. (2021) Batavia. Tissue targets are hydroponic leaf-lettuce sufficiency ranges, not a BPC elemental analysis (that analysis is not in this library).

## How to read a class

Order of evidence, per the Phase A contract: PDF in `research/` first, then `research/00-notes/`, then an open-access page. A `NASA-design-value` is a BPC or BVAD/MEC operating number. `peer-reviewed` is a journal paper. `extension-practice` is Cornell / e-GRO / seed-count practice. `approximation` is a conversion or a general crop-physiology coefficient applied to lettuce. `gap` is an honest estimate where the library has no number; the source string says what is missing and the caveat gives a sensitivity range. None of these production values is `unvalidated-fixture`.

## PDF vs the working extract

`research/00-notes/hydroponics-consumables-and-component-life.md` is a secondary extract. The Wheeler 2020 PDF wins where they differ.

| Claim | Working note | Wheeler 2020 PDF | Used |
| --- | --- | --- | --- |
| Lettuce water | ~2 L m⁻² d⁻¹ | Table 2: **2.1** L m⁻² d⁻¹ | 2.1 for the transpiration conversion |
| Lettuce RUE | 0.46 g mol⁻¹ | p. 10: **0.46** g mol⁻¹ total DM; nursery transplant 0.80 | **0.46** (direct-seeded BPC spacing) |
| Lettuce productivity | 6–8 g m⁻² d⁻¹ | p. 9 and Table 2: **6.2** typical, range 6–8 | context only |
| PAR units on p. 9 | — | “280 to 335 µmol m⁻² **d**⁻¹” | Typesetting error. Same page and p. 10 state 16/8 photoperiod, **300 µmol m⁻² s⁻¹**, 17.3 mol m⁻² d⁻¹. Used as µmol m⁻² s⁻¹ |

Cornell handbook vs Goto 1996 (both in the Cornell PDF): the production chapter sets DO stress at 4 mg L⁻¹ and crop failure below 3 mg L⁻¹ (pp. 18–19). Goto et al. 1996, cited on p. 38 of the same PDF, found no fresh- or dry-mass difference from 2.1 to 16.8 mg L⁻¹. Production threshold 4 mg L⁻¹ is used as `do_min`; the uptake factor below that threshold is a gap because neither source quantifies it.

## Conversions the code will not do

### RUE → kg structural per mol intercepted PAR

Wheeler 2020 p. 10, citing Wheeler et al. 2008: best lettuce RUE **0.46 g total oven-dry mass per mol PAR**, calculated on the planted area from sowing to harvest (no nursery).

```
0.46 g mol⁻¹ = 0.00046 kg mol⁻¹
```

Structural mass in this model is CH2O-equivalent and **excludes mineral elements**. NASA MEC biomass carbon fraction for lettuce is 0.40 (BVAD Table 4-119 / Cavazzoni). Pure CH2O is 12.011/30.026 = 0.400 carbon, so that BCF makes CH2O-equivalent mass numerically equal to reported dry mass. The JSON stores **0.00046 kg structural mol⁻¹**. Integration classed it `approximation`: the 0.46 g mol⁻¹ figure is NASA’s total dry mass, and calling that number structural mass assumes minerals are not extra.

If ash is treated as extra mass on top of a 0.40 C organics fraction, structural RUE would be lower (about 0.00039 at 15% elemental minerals). Sensitivity for a calibration run: **0.00035–0.00055**. The 0.80 g mol⁻¹ nursery-then-transplant figure is **not** used: Phase A plants occupy `footprint_m2` from emergence.

### Transpiration → kg per m² **leaf** per hour per kPa VPD

Wheeler Table 2 **2.1 L m⁻² d⁻¹** is a **canopy, cycle-average** number, including the long incomplete-cover period (explicit on p. 11). The model coefficient is per square metre of **leaf area**.

BPC lettuce: 23 °C, RH 65–75%. Magnus (the same coefficients as `watney_sim.units`) gives *e*<sub>s</sub>(23 °C) ≈ 2.80 kPa. At 70% RH, VPD ≈ **0.84 kPa**.

```
2.1 kg m⁻² d⁻¹ / 24 h / 0.84 kPa = 0.104 kg m⁻²_ground h⁻¹ kPa⁻¹
```

Exponential leaf growth to a harvest LAI of ~4–5 (19.2 plants m⁻² × ~0.24 m² leaf plant⁻¹ from Cornell 7 g DW shoot × 0.86 leaf × 40 m² kg⁻¹) implies a cycle-mean LAI near 2:

```
0.104 / 2 ≈ 0.052 kg m⁻²_leaf h⁻¹ kPa⁻¹
```

Independent check: Van Henten (1994) stomatal conductance 0.002 m s⁻¹ at 23 °C and 0.84 kPa gives ~0.053 kg m⁻² h⁻¹ kPa⁻¹. JSON stores **0.050**. This is an approximation, not a NASA leaf-level measurement. Sensitivity **0.03–0.08**. If the player runs a closed, high-LAI canopy at BPC humidity, harvest mass is almost insensitive to this coefficient until the tank is dry; water-use and pump-off stress are not.

### Tissue targets → mol element per kg **structural** dry mass

Literature sufficiency is percent of **oven-dry mass**, including minerals. The model target is mol per kg CH2O-equivalent.

Midpoints used (hydroponic leaf, not field wrapper-leaf):

| Element | % of total DM | Sources |
| --- | --- | --- |
| N | 4.50 | Bryson and Mills 2014 hydroponic 3.75–5.60; Veazie et al. 2024 sufficient 4.38–5.79; Langenfeld and Bugbee 2026 zero-discharge mean 4.4 |
| P | 0.60 | hydroponic 0.45–0.77; Veazie 0.58–0.96; Bugbee ZD 0.5 |
| K | 6.00 | hydroponic 3.0–6.5; Veazie 5.72–8.82; Bugbee ZD 7.7 |
| Ca | 1.10 | Veazie 0.79–1.36; Bugbee 1.0; hydroponic 1.25–2.50 |
| Mg | 0.40 | Veazie 0.31–0.56; Bugbee 0.4 |
| S | 0.30 | hydroponic 0.25–0.35; Veazie 0.19–0.30; Bugbee 0.3 |
| Fe | 0.0100 (100 mg kg⁻¹) | hydroponic 50–150; Veazie 78–149; Bugbee ~110 |

Elemental mineral mass in 1 kg total DM = 0.045+0.006+0.060+0.011+0.004+0.003+0.0001 = **0.1291 kg**. Structural fraction = **0.8709**. Then

```
target_mol_per_kg_structural = (%DM/100) / (kg mol⁻¹) / 0.8709
```

using `watney_sim.units.ELEMENT_MOLAR_MASS_KG`. This ignores oxygen in phosphate and sulfate; the contract tracks **elemental** mineral mass, not salt mass.

No BPC Waldmann’s Green ICP table is in this library. McKeehen et al. 1996 (cited by Wheeler) reported nitrate accumulation on nitrate-only N; BPC tissue N may sit at the high end of the range.

### Thermal time

Degree-hours: `max(0, T − t_base) × dt_h`. Habitat clock, not a sol.

- Emergence: Cornell radicle on day 2 at 20 °C → (20−4)×48 = 768 °C·h. Wheeler 3-day cover at 23 °C → 1368. JSON **1000** (~2.2 d at 23 °C).
- Harvestable: Wheeler 28 or 30 d at 23 °C. (23−4)×24×29 = **13224**. JSON **13200**. NASA MEC `tM` = 30 d after emergence.
- Senescent: no BPC bolting date. Lunn et al. 2024 saw bolting near 38 d after sowing under N stress. JSON **19200** ≈ 42 d at 23 °C.

Cornell 35-day seed-to-150 g-head at 24/19 °C and 17 mol m⁻² d⁻¹ is a different cultivar and a nursery-plus-pond schedule. It is not used for `harvestable_deg_h` because RUE and spacing are BPC numbers.

## Parameter table

Every `REQUIRED_CULTIVAR_KEYS` entry. Caveat is one sentence.

| Key | Value | Unit | Class | Source | Caveat |
| --- | --- | --- | --- | --- | --- |
| t_base_C | 4.0 | degC | extension-practice | Lettuce GDD base 4.0 °C; Paredes et al. 2025 used 4.5 | Not measured in the BPC; 3–5 °C is the usual band. |
| t_opt_low_C | 20.0 | degC | peer-reviewed | Carotti 2021; Cornell night/germination | Field heading lettuce prefers cooler nights; this is a CEA/hydroponic optimum. |
| t_opt_high_C | 24.0 | degC | peer-reviewed | Thompson 1998; Carotti 2021; Cornell p. 19; BPC was 23 °C | Plateau is 20–24 °C, not a unique peak. |
| t_max_C | 36.0 | degC | approximation | Carotti 2021 still grew at 32 °C | Zero-growth temperature was not measured; 33–40 °C for a sensitivity run. |
| germination_deg_h | 1000 | degC-hour | approximation | Cornell day-2 radicle; Wheeler 3-day cover | Emergence is not isothermal in either protocol. |
| harvestable_deg_h | 13200 | degC-hour | NASA-design-value | Wheeler 2020 pp. 9–10, 28–30 d at 23 °C | Waldmann’s Green only; Cornell bibb is 35 d from seed. |
| senescent_deg_h | 19200 | degC-hour | gap | Lunn 2024 bolting ~38 d AS; 42 d at 23 °C | No timed senescence in BPC; 35–50 d at 23 °C. |
| rue_kg_structural_per_mol_par | 0.00046 | kg/mol | approximation | Wheeler 2020 p. 10, 0.46 g mol⁻¹ | Total DM set equal to CH2O mass via BCF 0.40. Direct-seeded, not 0.80 nursery. |
| sla_m2_per_kg_leaf | 40.0 | m2/kg | peer-reviewed | Carotti 2021 Fig. 8 interpolated to ~300 µmol m⁻² s⁻¹ | SLA falls as PPFD rises; 27–44 m² kg⁻¹ across 200–750 µmol. |
| extinction_k | 0.9 | dimensionless | peer-reviewed | Van Henten 1994, 18 plants m⁻² | Planophile; heading types with overlap can differ. |
| footprint_m2 | 0.052083 | m2 | NASA-design-value | Wheeler 2020: 19.2 plants m⁻² | Cornell final spacing is 38 plants m⁻²; do not mix with BPC RUE. |
| co2_km_ppm | 400 | ppm | approximation | C3 half-saturation; Both 1998 light/CO2 substitution | No fitted Km in the library; 250–700 ppm. |
| co2_ref_ppm | 1100 | ppm | NASA-design-value | Wheeler 2020 p. 7, 1000 or 1200 ppm light | RUE already includes elevated CO2; do not ref at 400 ppm. |
| co2_mult_cap | 1.3 | dimensionless | approximation | Cornell 1500 ppm setpoint | Prevents runaway enhancement; 1.1–1.5. |
| growth_resp_fraction | 0.25 | dimensionless | approximation | Penning de Vries / SUCROS; Van Henten used 0.20 | Lettuce-specific growth respiration not in this library; 0.15–0.35. |
| maintenance_kg_per_kg_per_hour | 0.001 | 1/hour | approximation | Van Henten 1994, Q10=2 to 23 °C | Phase A has no Q10; 0.0005–0.002. |
| turgor_water_kg_per_structural_kg | 25.0 | kg/kg | extension-practice | Cornell 3.7% DM (Both 1998); Carotti 2.6–4.2% | Dry-matter fraction tracks PPFD; 20–35 kg kg⁻¹. |
| transpiration_kg_per_m2_per_hour_per_kPa | 0.05 | kg/m2/hour/kPa | approximation | Wheeler Table 2 canopy 2.1 L converted via VPD and mean LAI; Van Henten gs | Per leaf area, not the 2 L m⁻² d⁻¹ canopy figure; 0.03–0.08. |
| do_min_mg_L | 4.0 | mg/L | extension-practice | Cornell handbook pp. 18–19 | Goto 1996 (same PDF) found no effect down to 2.1 mg L⁻¹. |
| do_stress_uptake_factor | 0.4 | dimensionless | gap | No uptake-vs-DO curve in the library | 0.2–0.8; Goto implies ~1.0 down to 2.1 mg L⁻¹. |
| target_N_mol_per_kg | 3.69 | mol/kg | peer-reviewed | 4.5% DM → mol/kg structural | BPC nitrate-only culture may sit higher; 3.0–4.5 mol kg⁻¹. |
| target_P_mol_per_kg | 0.222 | mol/kg | peer-reviewed | 0.60% DM converted | 0.15–0.30. |
| target_K_mol_per_kg | 1.76 | mol/kg | peer-reviewed | 6.0% DM converted | Hydroponic K spans 3–10% DM; 1.0–2.5 mol kg⁻¹. |
| target_Ca_mol_per_kg | 0.315 | mol/kg | peer-reviewed | 1.10% DM converted | Tipburn is a Ca *distribution* problem, not a bulk-target problem. |
| target_Mg_mol_per_kg | 0.189 | mol/kg | peer-reviewed | 0.40% DM converted | 0.12–0.28. |
| target_S_mol_per_kg | 0.107 | mol/kg | peer-reviewed | 0.30% DM converted | 0.07–0.16. |
| target_Fe_mol_per_kg | 0.00206 | mol/kg | peer-reviewed | 100 mg kg⁻¹ DM converted | Roots accumulate Fe; whole-plant target is a compromise. |
| critical_tissue_ratio | 0.7 | dimensionless | approximation | Marschner-style critical ~70% of adequate | No lettuce dilution curve here; 0.5–0.9. |
| stress_hours_for_permanent_damage | 8.0 | hour | gap | K-State MF1169 NFT dry-out minutes–hours | 2–24 h; habitat 23 °C is milder than a hot greenhouse. |
| damage_fraction_per_stress_hour | 0.06 | 1/hour | gap | Scaled so damage 1 is ~1 d of severe stress | 0.02–0.15. |
| water_stress_below_fraction | 0.5 | dimensionless | gap | No transpiration-damage fraction in the library | 0.3–0.7. |
| edible_leaf_structural_fraction | 0.95 | dimensionless | approximation | Wheeler Table 1 HI 0.93; Cornell whole-head harvest | Phase A harvests leaves only, so HI will undershoot 0.93 by the stem fraction. |
| trait_rue_cv | 0.10 | dimensionless | gap | No within-lot RUE CV | 0.05–0.20. |
| trait_sla_cv | 0.10 | dimensionless | gap | No within-lot SLA CV | 0.05–0.20. |
| trait_transpiration_cv | 0.10 | dimensionless | gap | No within-lot transpiration CV | 0.05–0.20. |
| initial_structural_kg | 1.0e-6 | kg | extension-practice | ~1 mg thousand-seed mass | Emerged seedling, not an 11-day Cornell transplant. |
| initial_leaf_fraction | 0.90 | dimensionless | approximation | Remainder after 0.07 root + 0.03 stem | Constant allocation; real lettuce is more root-heavy as a seedling. |
| initial_root_fraction | 0.07 | dimensionless | approximation | Wheeler Table 1 inedible 1/14 | Van Henten used 0.15; 0.05–0.15. |
| initial_stem_fraction | 0.03 | dimensionless | gap | Rosette until bolt; fractions must sum to 1 | 0.01–0.05. |

Ladder checks: `4.0 < 20.0 ≤ 24.0 < 36.0`. `1000 < 13200 < 19200`. Leaf+root+stem = 1. `growth_resp_fraction` 0.25 ∈ [0, 1). Trait CVs ≥ 0. `critical_tissue_ratio` 0.7 ∈ (0, 1]. `do_stress_uptake_factor` 0.4 ∈ [0, 1]. `edible_leaf_structural_fraction` 0.95 ∈ (0, 1].

## Three parameters that most change harvest mass

In this hourly model, harvest structural mass is almost linear in intercepted PAR after the temperature, CO2, and nutrient multipliers. The three coefficients whose uncertainty moves a 30-day head the most:

1. **`rue_kg_structural_per_mol_par`** — scales every hour of gross photosynthesis. The 0.46 vs 0.80 g mol⁻¹ spacing choice is a 74% mass error if someone applies the nursery figure to a fixed footprint. Even the ash/CH2O interpretation is a ~15% band.
2. **`sla_m2_per_kg_leaf`** — sets LAI and therefore interception while the canopy is open. Wheeler p. 11 says most of the lettuce cycle is incomplete cover; Carotti’s SLA range 27–44 m² kg⁻¹ is a large early-growth lever.
3. **`harvestable_deg_h`** (with the temperature ladder) — harvest is a thermal-time gate, not a mass gate. A 4 °C error in `t_base` or a 5-day error in harvest date at 23 °C is ~15–20% of the BPC cycle and compounds with exponential leaf area.

`growth_resp_fraction` is a close fourth (0.15 vs 0.35 is a 27% net-assim swing). Transpiration does not change harvest mass until the reservoir is the limit.

## What this file does not claim

- It is not a Farquhar–von Caemmerer–Berry leaf, not SUCROS, and not the NASA MEC. D3’s hourly RUE × multipliers is the frozen Phase A hypothesis.
- Tipburn is not a state. Cornell needed downward airflow to run 17 mol m⁻² d⁻¹; the model has no Ca-delivery-to-meristem term.
- Ethylene in a tight cabin (Wheeler 2020 Fig. 5) is not represented.
- Photoperiod and bolting genetics are collapsed into `senescent_deg_h`.
- Maintenance has no Q10 and no organ split beyond the constant allocation fractions.

## References (PDFs in this library first)

- Wheeler, R. M. (2020). *NASA’s Contributions to Vertical Farming*. NASA/TM-20205008832. Especially pp. 6–11, Tables 1–2.
- Cornell CEA (Brechner, Both, and staff). *Hydroponic Lettuce Handbook*. Setpoints pp. 17–19; production pp. 20–25; Goto 1996 and Both 1998 abstracts in Chapter 7; stock recipes in the Appendix.
- Working extract: `research/00-notes/hydroponics-consumables-and-component-life.md` (secondary).
- Lunn, G., et al. (2024). Nitrogen accountancy in space agriculture. *npj Microgravity* 10:90. Waldmann’s Dark Green, bolting, MEC context.
- Marr, C. W. *Hydroponic Systems*. K-State MF-1169. NFT pump-off kill timer.

Open-access, used to fill gaps:

- Carotti, L., et al. (2021). Plant factories are heating up. *Front. Plant Sci.* 11:592171. Temperature ladder, SLA vs PPFD.
- Thompson, H. C., et al. (1998). Shoot and root temperature effects on lettuce. *J. Amer. Soc. Hort. Sci.* 123:361–364. (Cited in the Cornell handbook PDF.)
- Van Henten, E. J. (1994). Validation of a dynamic lettuce growth model. *Agricultural Systems* 45:55–72. `k = 0.9`, respiration coefficients, 0.15 root fraction. Parameters as reported in later open reproductions (Talbot; Arizona theses).
- Veazie, P., et al. (2024). Data-driven lettuce leaf-tissue ranges. *HortScience* 59(3).
- Langenfeld, N. J., and Bugbee, B. (2026). Using mass-balance principles to optimize nutrition of lettuce. *Front. Plant Sci.* 17:1885837. Measured whole-plant tissue under zero-discharge hydroponics.
- Bryson, G. M., and Mills, H. A. (2014) hydroponic leaf-lettuce sufficiency, as tabulated in the e-GRO lettuce nutritional factsheet.
- Both, A. J., et al. (1998). Coordinated PAR and CO2 for hydroponic lettuce. *Acta Hort.* 456:45–51. (Abstract in the Cornell handbook.)
- Goto, E., et al. (1996). Dissolved oxygen and lettuce in floating hydroponics. *Acta Hort.* 440:205–210. (Abstract in the Cornell handbook.)
