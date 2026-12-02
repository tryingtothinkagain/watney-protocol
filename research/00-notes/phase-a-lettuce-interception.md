# Phase A lettuce interception (why cycle-mean *f* stays near 0.26)

**Date:** 2026-11-01
**Author:** S9 lettuce science consultant
**Status:** Explanation only. Code, JSON, tests, brief, catalog, and D-014 were not edited. No coefficient was retuned. Tomato stays closed.
**Model:** `0.1.0-phase-a`

S7 reported a cycle-mean intercepted fraction of about 0.26 on the production 30-day bench, and a full-cover ceiling after the 0.25 growth-respiration factor of 8.94 g m⁻² d⁻¹. This note explains that 0.26 from the existing LAI path. It does not invent a second growth formula. It does not withdraw D-014. Editing `rue_kg_structural_per_mol_par` does not open tomato.

---

## Code path (unchanged)

From `sim/watney_sim/plant/lettuce.py`, the same lines the contract already writes:

```
alive_leaf = leaf_kg * (1 - permanent_leaf_damage_fraction)
leaf_area = sla_m2_per_kg_leaf * trait_sla * alive_leaf
lai = leaf_area / footprint_m2
intercepted = 1 - exp(-extinction_k * lai)
par_mol = par_mol_m2_s * footprint_m2 * dt_s * intercepted
```

Production JSON (`sim/data/cultivars/lettuce.json`):

| Key | Value | Class |
| --- | ---: | --- |
| `extinction_k` | 0.9 | peer-reviewed (Van Henten 1994, planophile, 18 plants m⁻²) |
| `sla_m2_per_kg_leaf` | 40.0 | peer-reviewed (Carotti 2021, ~300 µmol m⁻² s⁻¹) |
| `footprint_m2` | 0.052083 | NASA-design-value (Wheeler 2020, 19.2 plants m⁻²) |
| `initial_structural_kg` | 1×10⁻⁶ | extension-practice (1 mg seedling) |
| `initial_leaf_fraction` | 0.9 | approximation |

`create_plant` opens at `germination_deg_h`, so the three plants are `vegetative` at hour 0 and photosynthesis is on. Damage is 0 on this pump-on bench. Trait SLA and RUE still roll from seeds 1/2/3 (`trait_*_cv` 0.10, class `gap`).

The intercepted **fraction** is `1 − exp(−k·LAI)`. Multiplying by `footprint_m2` converts that fraction into moles on the planted cell. Cycle-mean *f* is the time average of the fraction, not a second carbon identity.

---

## Production bench LAI

Same cabin and stepper as `sim/tests/test_bench.py` `test_thirty_day_crop_stays_closed`: `create_plant`, `build_rig`, `step_nft`, seeds 1/2/3, PAR 3.0×10⁻⁴ mol m⁻² s⁻¹, pump on, 30 days, `dt` 3600 s. Production `lettuce.json` and `half_hoagland.json`. Temp script imported that path, printed LAI, and was deleted.

Hour 0 is the `create_plant` state before any step. Hour 360 is mid-cycle (15.0 d). Hour 720 is after 720 hourly steps. Mean is the three-plant mean. Intercepted fraction is computed from that hour’s LAI with the formula above.

| Hour | Structural kg (3 plants) | Mean LAI | Mean intercepted fraction |
| ---: | ---: | ---: | ---: |
| 0 | 3.00×10⁻⁶ | 0.000730 | 0.000657 |
| 240 (day 10) | 8.42×10⁻⁵ | 0.0207 | 0.0184 |
| 360 (day 15, mid-cycle) | 4.446×10⁻⁴ | **0.110** | **0.0926** |
| 480 (day 20) | 1.950×10⁻³ | 0.481 | 0.331 |
| 600 (day 25) | 5.625×10⁻³ | 1.38 | 0.663 |
| 720 (day 30) | **0.011000521248121266** | **2.70** | **0.882** |

Hour-720 structural mass matches S7 and P2. Hour-0 / 240 / 480 / 600 / 720 intercepted fractions match S7’s table (S7 rounded 0.00066 / 0.018 / 0.331 / 0.663 / 0.882).

Cycle-mean intercepted fraction, mean of the 720 values that actually scaled PAR (hours 0–719): **0.2557**. That is S7’s **0.26**. Including the hour-720 snapshot changes the mean by 0.001 (0.2565). Cycle-mean LAI over the same 720 hours: **0.537**.

Per plant at the three requested hours:

| Hour | lettuce-1 LAI (*f*) | lettuce-2 LAI (*f*) | lettuce-3 LAI (*f*) |
| ---: | ---: | ---: | ---: |
| 0 | 0.000739 (0.000665) | 0.000753 (0.000678) | 0.000697 (0.000627) |
| 360 | 0.0749 (0.0652) | 0.194 (0.160) | 0.0596 (0.0522) |
| 720 | 2.20 (0.862) | 4.05 (0.974) | 1.85 (0.810) |

Trait SLA multipliers: 1.069, 1.090, 1.009. Trait RUE: 0.927, 1.091, 0.948. All three `harvestable` at hour 720; damage 0. Lettuce-2’s harvest LAI 4.05 sits in the physiology note’s informal harvest LAI 4–5 (Cornell 7 g conversion, not a BPC LAI series). The three-plant mean harvest LAI is 2.70 because mean harvest mass is 3.67 g structural/plant, not 7 g.

Hour-0 arithmetic, trait-SLA = 1: leaf 0.9 mg, area 40 × 9×10⁻⁷ = 3.6×10⁻⁵ m² (0.36 cm²), LAI = 3.6×10⁻⁵ / 0.052083 = 6.91×10⁻⁴, *f* = 1 − exp(−0.9 × 6.91×10⁻⁴) = 6.22×10⁻⁴. Real hour-0 means are a few percent higher because all three SLA traits landed above 1. Equivalent square: 0.62 cm of leaf on a 22.8 cm cell (`√footprint` = 0.228 m). Cover is about 0.073% of the planted cell. At this LAI, Beer and *k*·LAI are the same number.

---

## Why the cycle mean is ~0.26 rather than a closed canopy

The canopy **does** close, but only at the end. Mean *f* = 0.882 at hour 720. Closed-canopy LAI at *k* = 0.9: *f* = 0.80 needs LAI 1.79; *f* = 0.90 needs LAI 2.56. Mean LAI first exceeds 1 at hour 558 (day 23.3). Mean *f* first exceeds 0.50 at hour 541 (day 22.5) and 0.80 at hour 664 (day 27.7).

| Share of the 720 stepped hours | Value |
| --- | ---: |
| mean *f* < 0.05 | 43% |
| mean *f* < 0.10 | 51% |
| mean *f* < 0.50 | 75% |
| mean *f* ≥ 0.80 | 7.8% |
| mean LAI ≤ 1 | 77% (hours 0–557) |

Daily mean *f*: day 1 = 0.00077, day 10 = 0.016, day 15 = 0.079, day 20 = 0.298, day 25 = 0.631, day 30 = 0.867. Mid-cycle is still an open canopy: even lettuce-2 at hour 360 has LAI 0.194 and *f* = 0.160.

LAI grows by a factor of about 3700 from hour 0 to 720. Most of the planted-area photons therefore hit empty cell. The time average of a right-skewed LAI path is not the interception of the mean LAI: 1 − exp(−0.9 × 0.537) = 0.383, versus the true mean *f* = 0.256.

Wheeler 2020 p. 11 already says a large portion of the lettuce cycle occurs before canopy cover is complete (the same sentence the physiology note used for 2.1 L m⁻² d⁻¹). Incomplete cover is not a coding accident. What this tree actually integrates is more open than the physiology note’s transpiration conversion, which took exponential growth to harvest LAI ~4–5 and a **cycle-mean LAI near 2**. This run’s cycle-mean LAI is 0.54. A constant LAI of 2 at *k* = 0.9 would intercept 0.83. No BPC LAI time series is in the library, so this note does not claim 0.26 is Wheeler’s measured cover fraction. It is this model’s cover fraction on this bench.

S7’s paper identity still holds: 8.94 g m⁻² d⁻¹ × 0.256 ≈ 2.29, next to the reproduced 2.35 (CO2 multiplier above 1; maintenance and trait CVs move the last 0.06). This note does not re-open that comparison.

---

## Dominant reason: planted-area footprint, not `extinction_k`, not SLA-per-kg

Three candidates, same LAI trajectory, **frozen-path** (recompute `1 − exp(−k'·LAI')` on the production hours 0–719; plants are not re-grown). This isolates geometry. It is not a second growth formula.

| Frozen-path change | Cycle-mean *f* |
| --- | ---: |
| Production (*k* = 0.9, SLA 40, footprint 0.052083) | **0.256** |
| *k* = 0.5 | 0.180 |
| *k* = 1.0 | 0.270 |
| *k* = 1.2 | 0.295 |
| *k* = 2.0 | 0.362 |
| SLA × 2 (LAI × 2) | 0.348 |
| SLA 27 (Carotti low) | 0.204 |
| SLA 44 (Carotti high) | 0.269 |
| footprint × 0.5 | 0.348 |
| footprint 1/38 m² (Cornell final spacing) | 0.347 |

**`extinction_k` is not the reason.** 0.9 is already a planophile coefficient. At harvest LAI 2.70 it yields *f* ≈ 0.88–0.91. Frozen-path doubling to *k* = 2.0 only lifts the cycle mean to 0.36, still an open-cycle number. *k* scales *f* almost linearly while LAI ≪ 1, and that is most of the crop; it cannot turn milligram LAI into a closed cycle.

**The leaf-area equation is not a chronic under-count of area per kilogram.** `leaf_area = SLA × trait_sla × alive_leaf` with SLA 40 m² kg⁻¹. At hour 720 that formula has already closed the canopy (mean *f* = 0.882). Carotti’s sourced SLA band 27–44 only moves frozen-path cycle-mean *f* from 0.20 to 0.27. Setting leaf fraction to 1.0 (in-memory re-run, not applied) raised live cycle-mean *f* to 0.336. The numerator is small because the plant is small, not because SLA is mis-coded.

**The planted-area footprint is the dominant reason among those three.** LAI is leaf area on the 0.052083 m² BPC cell from hour 0. A 0.9 mg leaf at SLA 40 is 0.36 cm² on a 523 cm² cell. That is Beer's law on planted-area LAI for a milligram seedling assigned the full thinned BPC spacing at emergence. *f* stays near *k*·LAI ≈ 0 until leaf mass fills the cell, which this bench does in the last week. Among *k*, SLA×leaf, and footprint, the denominator plus the 1 mg start is what keeps the cycle mean at 0.26 rather than a closed canopy.

In-memory re-runs (same stepper, params copied, **not written into JSON**): sourced-band SLA 44, crop still alive, cycle-mean *f* = 0.328, hour-720 *f* = 0.950. Half footprint, crop still alive, cycle-mean *f* = 0.320 (per-plant PAR also halves, so LAI compounding is weaker than the frozen-path 0.348). Unsourced 2×SLA, 2×*k*, or a 100 mg start did raise cycle-mean *f* (0.46 / 0.66 / 0.63) and then emptied the 10 L tank and drove `permanent_leaf_damage_fraction` to 1 before hour 720. Those are not sourced, and they are not applied.

---

## What would raise interception (not applied, not a fix)

Without editing `rue_kg_structural_per_mol_par`, cycle-mean *f* moves only if LAI is higher earlier, or if *k* is higher. On this tree that means one of:

1. **A sourced starting leaf area that is not 0.9 mg on 0.052083 m².** Transplant or nursery mass. The physiology note is silent on a transplant mass and on a day-9 thinning mass, and it already refused the 0.80 g mol⁻¹ nursery RUE. This note does not invent a mass.
2. **A sourced denser spacing** (smaller `footprint_m2`). Cornell 38 plants m⁻² versus BPC 19.2. Frozen-path cycle-mean *f* ≈ 0.35. The physiology note already says not to mix Cornell spacing with BPC RUE. Halving footprint also changes the g m⁻² denominator.
3. **A sourced SLA above 40.** Carotti 44 is the top of the cited band and, re-grown, yields cycle-mean *f* = 0.33. Still not a closed cycle. Doubling SLA is outside that band.
4. **A sourced *k* above 0.9.** Van Henten 0.9 is already planophile. There is no library number that closes this cycle by *k* alone.

Setting intercepted = 1 in the carbon path would skip Beer's law rather than raise interception. That is S7’s planted-area-RUE-on-intercepted-PAR issue. It is a later written decision, not this ticket, and it is still a change in how RUE is applied even if the JSON value stays 0.00046.

None of the above is applied. None of it is a fix. A later sourced revision of interception, spacing, or starting mass would still have to be compared to Wheeler 6–8 as a sowing-to-harvest planted-area band, and it would still have to live with this bench’s 10 L tank.

D-014 remains in effect. This note does not withdraw it. Editing RUE does not open tomato.

---

## Verdict

The cycle-mean intercepted fraction is 0.2557 (S7’s 0.26) because LAI on the planted BPC cell starts at 7.3×10⁻⁴ and is still 0.11 at mid-cycle. Harvest is a nearly closed canopy (mean LAI 2.70, mean *f* = 0.882). `extinction_k` = 0.9 is not the miss. The SLA×leaf formula is not the miss; it closes the cell once there is enough leaf. The dominant reason is the planted-area footprint as LAI denominator from a 1 mg seedling assigned 0.052083 m² at emergence, so 51% of hours still intercept less than 0.10 of incident PAR.
