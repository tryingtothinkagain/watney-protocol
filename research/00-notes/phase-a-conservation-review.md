# Phase A conservation review (CH2O identity, pH, EC, cabin, tolerances)

**Date:** 2026-10-31
**Author:** S3 conservation reviewer
**Authority:** `docs/PHASE_A_CONTRACT.md`, brief §5.5 / §13.5 / §14.3
**Status:** Review only. No code, JSON, brief, or catalog edits.
**Model under review:** `0.1.0-phase-a` — `CO2 + H2O -> CH2O + O2`, minerals as moles beside structural mass.

This note is the written critique the roadmap asked for. It answers six questions an engineer can apply. Each conclusion is tagged **acceptable-for-phase-A** or **must-fix-before-tomato**. It does not propose a replacement growth model.

---

## Verdict

The Phase A identity is a closed bookkeeping rule for an hourly lettuce NFT bench in a pressurized cabin, not a tissue-composition model. It conserves the pools the brief names (water, carbon, N, P, K, Ca, Mg, S, Fe) if the ledger identities in §6 are tested, not only if `check_plant_delta` returns. Ship crude pH drift and leave EC unavailable. Do not treat a run as a hypothesis about real lettuce protein, nitrate oxygen, ash, oven-dry mass, or cabin O2 yield. Keep the 1e-9 kg stoichiometry check; do not use 1e-12 as the 30-day crop identity.

---

## 1. What the CH2O identity gets right for an hourly lettuce bench

**Conclusion: acceptable-for-phase-A.**

The frozen identity in `sim/watney_sim/units.py` and `stoichiometry.py` is:

```text
CO2 + H2O -> CH2O + O2
structural_kg = co2_mol_from_atm * CH2O_MOLAR_MASS_KG
water_fixed_kg = co2_mol_from_atm * H2O_MOLAR_MASS_KG
o2_mol_to_atm  = co2_mol_from_atm
```

with `CH2O_MOLAR_MASS_KG = 0.030026268` and `H2O_MOLAR_MASS_KG = 0.018015268`. Mineral elements are moles on the plant and in the tank, not mixed into that mass. `mineral_mass_kg` is elemental mass, not hydrated salt mass.

For one hourly lettuce step, that rule gets the following right.

**Carbon cannot appear from light.** Gross assimilation is kg of CH2O-equivalent. Net structural change is the same number of moles as cabin CO2 removed (or returned, if maintenance respiration dominates). `check_plant_delta` will reject a leaf that grew without carbon. That is the brief §14.3 “biomass must not grow indefinitely from nothing” test, stated in moles.

**Water has three named jobs, not one.** Transpiration moves solution water to `atm.condensate_kg`. Stoichiometric `water_fixed_kg` leaves the H2O pools and is the hydrogen/oxygen bound into CH2O. Tissue water is a turgor store (`tissue_water_kg`) that can refill from the tank or shrink back into it. The contract water identity

```text
(solution_water + tissue_water + condensate)_after - before + water_fixed_kg == 0
```

is the right closed-step statement: transpiration is internal to the H2O pools; fixed water is the only H2O that leaves those pools. That matches the systems note (`research/00-notes/hydroponics-consumables-and-component-life.md`): most NFT water use is transpiration, recovered as condensate in the NASA Biomass Production Chamber; imported water is leak, dump, and biomass-bound water. Phase A does not auto-return condensate. That is honest. Destroying transpired water, or refilling the tank from nowhere, would not be.

**Oxygen is paired with carbon on purpose.** Photosynthetic quotient 1.0 is the carbohydrate case. For an hourly bench whose only gas accounts are `atm.co2_mol` and `atm.o2_mol`, pairing them keeps the atmosphere ledger closable. Maintenance may reverse the sign (CO2 out, O2 in). The checker allows that.

**Minerals sit beside structure, so they are not invented carbon.** Uptake is a transfer of moles from `sol.{id}.{E}_mol` to `plant.{id}.{E}_mol`. Harvest splits those moles. Phase A forbids exudation. That is the brief §5.5 rule: nutrient uptake transfers material; losses must be identifiable. Dilution (growth with a lag of one hour before the tissue ratio slows the next step) is a conservation-legal way to let the tank run down without creating N, P, or K.

**The carbon fraction is in the right ballpark for a first lettuce.** CH2O is 40.00% C by the frozen molar masses. NASA modified-energy-cascade crop models (Lunn et al. 2024, citing the MEC family) treat biomass carbon fraction as a named parameter near that value and convert carbon gain to dry mass with it. Wheeler (2020 TM) reports lettuce as oven-dry mass and RUE in g dry mass per mol PAR. Using one carbohydrate identity, rather than a fitted carbon fraction plus a second organic-mass identity, is what makes hourly closure a single algebraic check. The roadmap already chose that: do not break molar closure to look more detailed.

**The boundary is a shared NFT tank plus a well-mixed cabin volume.** Plants in sorted `plant_id` order see an updated reservoir. That is the brief §5.4 shared-system rule. Ideal-gas CO2 ppm from `co2_ppm` is the right conversion for that well-mixed volume.

None of this says lettuce tissue is starch. It says: if D3 emits a legal `PlantDelta` and D4 posts it to the named accounts, an hourly lettuce bench will not create or destroy the conserved pools by arithmetic accident.

---

## 2. Where it will mislead someone who treats a sim result as a hypothesis about real lettuce

**Conclusion: acceptable-for-phase-A if the player-facing limitations sentence in §3 is used and harvest is never labeled oven-dry or fresh-head mass. must-fix-before-tomato: do not size cabin O2, dietary protein, fertilizer salt mass, or fruit quality from these pools without changing what is reported. Do not add a second growth model to paper over this.**

Brief §8.4: a result is interesting inside the sim, credible after uncertainty work, and actionable for the real world only after independent checks. The five traps below are how a legal run becomes a false hypothesis.

### Protein and reduced nitrogen

Real lettuce dry matter is not CH2O. Leaf tissue carries protein, nucleic acids, and chlorophyll. Lunn et al. 2024 grew Waldmann’s Green hydroponically and measured whole-plant nitrogen on the order of 0.36% of fresh mass (about 7% of dry mass if water is 95%, NASA’s reference water fraction in that paper). Protein is roughly 6.25 × N, so several tens of percent of dry mass can be reduced-N compounds, not carbohydrate.

Reducing nitrate is not in the identity. Approximate plant physiology:

```text
NO3- + 8 e- + 10 H+ -> NH4+ + 3 H2O
```

Those electrons come from the same photochemistry that would otherwise fix CO2. Two consequences a player will get wrong:

1. **O2 released per CO2 taken up is not 1** when the crop is reducing nitrate. Extra water is split; extra O2 appears that is not matched by CH2O. NASA BPC lettuce was nitrate-only (Wheeler 2020). A life-support claim of “this bench’s O2 equals its CO2 scrub” overstates oxygen from a nitrate-fed leaf canopy and understates reductant cost.
2. **Structural kg is not dietary protein and is not dry biomass for a nutrition ledger.** D-007 already defers flavor and diet. Keep it that way through lettuce. Tomato fruit is more sugar than leaf is, so CH2O is *less* wrong as fruit carbon, and *more* wrong if someone then treats fruit `element_mol["N"]` as protein without a conversion and a water basis.

Phase A may keep CH2O and the N mole pool. It must not print “protein” or “O2 for one crew member” from those accounts.

### Nitrate oxygen

The contract already names this gap: oxygen atoms inside nitrate are not in the water pool. Half-strength Hoagland nitrogen is nitrate. One mole of N as `NO3-` is 14.007 g of N and 48 g of oxygen. The ledger moves `N_mol` and `water_kg`. It does not move those three oxygen atoms.

What breaks if someone forgets:

- **Solution mass is not `water_kg + mineral_mass_kg`.** Elemental `mineral_mass_kg` omits nitrate oxygen, phosphate oxygen, sulfate oxygen, and the rest of every salt. Fertilizer import mass for ESM (BVAD 90–100 kg salt per crew-member-year, cited in the hydroponics note) is salt mass, not elemental N+P+K.
- **pH rise from nitrate uptake is a charge story, not a CH2O story.** The crude pH term is a stand-in for that (see §3). It does not restore the missing oxygen atoms.
- **When N is reduced, nitrate oxygen becomes water.** That water is real and is not `water_fixed_kg`. `water_fixed_kg` is only the stoichiometric H2O in the carbohydrate identity.

Do not “fix” this by stuffing nitrate oxygen into CH2O or by changing `o2_mol_to_atm`. That would break the one identity the checker can test. Leave it as a labeled mass-basis gap until a later phase tracks ions.

### Ash

K, Ca, Mg, P, S, Fe (and N, which is not ash) sit beside structural mass. Oven-dry lettuce includes those minerals. Wheeler 2020 dried BPC harvests at 70 °C and reported that dry mass. Leaf ash is commonly on the order of 10–20% of dry mass in leafy greens; it is not zero.

If the UI or a notebook says `leaf_kg + root_kg + stem_kg` is “dry mass”, the number is low by the elemental mass and is the wrong organic formula besides. Harvest product is three fields (`structural_kg`, `water_kg`, `element_mol`) on purpose. Summing only the first two is not a fresh head. Summing the first only is not an oven-dry head. A legal display of “model dry mass” is structural plus `mineral_mass_kg`, still labeled CH2O-equivalent plus elemental minerals, not 70 °C oven-dry.

Tomato fruit ash is usually a smaller fraction than leaf ash. That does not make `structural_kg` oven-dry fruit. It makes a silent relabel more tempting.

### Fresh-mass reporting

Edible lettuce is a water crop. Lunn et al. 2024 use a NASA reference fresh-weight water fraction of 0.95. Cornell’s handbook sizes a 150 g (5 oz) leaf-lettuce head at day 35. Wheeler harvested Waldmann’s Green at 28–30 days and recorded fresh mass, then dried it. Phase A tissue water is `turgor_water_kg_per_structural_kg * structural_kg`, a constant ratio, refilled after transpiration and `water_fixed`.

A player who reports `structural_kg` as a head, or who converts with 0.95 water and ignores minerals, will not match Cornell grams or Wheeler fresh mass. VPD, harvest clock, and cultivar change real water content; the model does not. Transpiration in the model can empty the tank and still leave the turgor ratio almost constant if refill succeeds — wilt is a stress/damage flag, not a measured dry-down of tissue. That is acceptable for an hourly conservation bench. It is a false hypothesis about a wilted head’s fresh weight.

### One-hour dilution

D3 computes this hour’s growth from *current* tissue ratios, then takes up enough of each element to chase `target * new_structural`. If the tank cannot pay, tissue dilutes and the *next* hour slows. A plant that starts at target grows until the tank is empty.

That is conservation-legal and matches the spirit of a critical dilution curve on a one-hour grid. It will mislead as biology in four ways:

1. **A full hour of growth with a dry tank is allowed.** On a 30-day lettuce (about 720 hours) that lag is 0.14% of the crop. It is not a claim that lettuce grows a day without N.
2. **The target mol/kg is constant.** Real well-fed lettuce N concentration falls as the plant gets larger. A constant target over-demands N on a large plant or under-demands it on a seedling. That is a parameter/shape issue for S1, not a conservation bug.
3. **Liebig minimum across seven elements, no luxury uptake past target, no toxicity from a rich tank.** Lunn’s excess-ammonium lettuce grew *less* than the normal N treatment. Phase A cannot reproduce that. Excess is invisible once tissue is at target.
4. **Elements are not in organs.** Harvest removes a leaf-mass fraction of *whole-plant* water and of each element pool. For a vegetative lettuce that is mostly leaf, the error is bounded. For tomato fruit, whole-plant Ca diluted over an hour is not blossom-end rot, and a leaf harvest fraction is not a fruit.

Do not replace dilution with a new assimilation formula in Phase A. Do not describe a one-hour empty-tank step as “lettuce does not need nitrogen.”

---

## 3. Crude pH drift and EC unavailable — may Phase A ship?

**Answer: yes.**

**Conclusion: acceptable-for-phase-A.** Keep pH as the labeled update in the contract. Do not invent EC. **must-fix-before-tomato** only if tomato work lets pH or a fake EC change precipitation, Ca availability, or player-visible “solution strength” without a sourced ion model.

Contract pH, after a plant step, clamped 0–14:

```text
ph += ph_rise_per_mol_N * nitrogen_uptake_mol
ph -= ph_drop_per_mol_H * acid_H_mol
```

Acid also adds nitrogen: `acid_N_mol_per_mol_H * acid_H_mol` into solution N (nitric acid). That N path is the conservation-relevant half, and it is the NASA BPC practice: nitrate-only feed, pH rises, 0.4 M HNO3 holds pH 5.8 (Wheeler 2020). Cornell’s lettuce handbook uses pH 5.6–6.0 and treats pH as the control on *availability*, which Phase A does not model.

Why the drift is crude, and why that is still shippable:

- The coefficient is pH per mole N, not Δ[H+] per mole N per litre. pH is logarithmic. Buffer capacity (phosphate, bicarbonate) is missing. **Volume is missing:** the same N uptake should swing a shrinking tank harder than a full one. Transpiration concentrates the real solution; the formula does not.
- Cation uptake (K+, Ca2+, Mg2+) and anion uptake (NO3-, H2PO4-, SO42-) both move charge. Only N appears.
- Ammonium would drop pH. Phase A half-Hoagland is a nitrate story if S2 follows Wheeler. Lunn’s mixed nitrate/ammonium experiment is outside this drift.
- D3 does not read pH to limit uptake, precipitate P, or burn roots. The number is a control/display state plus an acid-N source. Growth does not secretly depend on a fake pH.

EC must stay unavailable. Brief §5.4: EC is an aggregate observation, not a substitute for tracking each nutrient. Cornell: uptake lowers EC; transpiration raises it; operators dose stock or add water. Wheeler controlled 1.2 dS m−1. Computing a dS m−1 from elemental moles without charges, ion pairs, and temperature would be a fake sensor. An unavailable flag is the scientifically honest product. A slider labeled EC that does not equal a conductivity would violate brief §13.5 (do not imply a plausible model is validated) and the player-is-not-omniscient rule.

Acid N must still conserve: a dose increases `sol` + `plant` + `harvest` N by exactly the nitric-acid contribution plus any explicit N dose. That is a §6 check, not a pH check.

**Sentence that must appear in player-facing limitations later:**

> This build conserves water, carbon, and elemental N–Fe under a carbohydrate (CH2O) identity with minerals as moles beside structural mass; pH is a labeled nitrate/acid drift that does not change availability, electrical conductivity is unavailable until a sourced ion formula exists, and a harvest is not oven-dry weight, fresh-head weight, dietary protein, fertilizer-salt mass, or cabin oxygen yield of real lettuce.

---

## 4. Pressurized Earth-normal cabin versus open Martian air

**Answer: yes — a pressurized Earth-normal cabin (setpoint temperature, setpoint humidity, ideal-gas CO2 ppm) is the correct first boundary for a Martian farm module. Open Martian air is the wrong boundary.**

**Conclusion: acceptable-for-phase-A.**

Wheeler 2020: crop production for life support has to run inside protected, controlled environments; the BPC was a closed chamber, doors closed leakage 5–10% vol/day, CO2 1000 or 1200 ppm in the light, O2 near 21 kPa, RH 65–75%, NFT reservoirs outside with headspace vented back to the chamber, condensate from cooling coils through ion exchange and back to the tanks. That is a cabin, not a field on the regolith.

Open Mars is not a lettuce environment: ~0.6 kPa total pressure, CO2-dominated, negligible O2, temperatures far below `t_base_C`, no stable liquid root-zone. Putting Phase A plants in “ambient Mars” would not be more realistic; it would be a different, lethal scenario that the hourly model is not built to run.

What “Earth-normal” is allowed to mean here, and what it is not:

| Piece | Phase A meaning | Not a claim |
| --- | --- | --- |
| Pressure ~101 kPa in `EnvironmentState` | Ideal-gas moles for `co2_ppm`; BPC ran at one atmosphere | Future Mars greenhouses must be 1 atm. Reduced pressure is an ESM trade for a later facility, not a lettuce-kernel bug |
| Temperature setpoint | Thermal time and the temperature multiplier see a commanded T | Cabin air is uncoupled from lamp heat (Phase C) |
| Humidity setpoint | VPD from setpoint RH; transpiration still posts to condensate | RH emerges from water balance. Real RH is HVAC capacity versus canopy. Setpoint + condensate pool is the split that conserves water without a chiller model |
| Ideal-gas CO2 ppm | Well-mixed volume, `co2_mol / dry_air_mol * 1e6` | Instant perfect mixing of a large habitat, or 400 ppm as the NASA operating point. BPC used 1000–1200 ppm in the light; that is a parameter (`co2_ref_ppm`), not a boundary type |
| Habitat clock, not a sol | Contract §4 | Diurnal Mars light or 24.7 h days |

Condensate as a holding account, not an automatic tank refill, is the conservation translation of the BPC recycle loop: the water still exists; returning it is a process. The hydroponics note’s logistics line stands: do not charge the player the full ~2 L m−2 d−1 lettuce transpiration as lost import.

Do not open the module to Mars atmosphere in order to “feel more Martian” before tomato. A later reduced-pressure or CO2-rich greenhouse is a new boundary condition on the same identities, not a reason to abandon them.

---

## 5. Test tolerances: 1e-9 kg stoichiometry and 1e-12 ledger

**Conclusion: 1e-9 on the per-step CH2O check is acceptable-for-phase-A. 1e-12 as a 30-day closed-crop identity is too tight. must-fix-before-tomato: D7 (and any 720-hour D4 scenario) must not reuse 1e-12 for water/element sums.**

The frozen checker uses one absolute `tol=1e-9` on mixed units (kg of structure and fixed water, mol of CO2/O2, mol of elements). The frozen ledger uses `tol=1e-12` for overdraft and `assert_nonnegative`.

Scale of a lettuce hour: Wheeler RUE 0.46 g dry mass per mol PAR; a small plant’s hourly structural gain is milligrams to tenths of a gram; a 30-day edible head is tens of grams fresh, a few grams structural. `1e-9` kg is one microgram. Worst-case, 720 hours each hiding a 1e-9 kg leak is 0.72 mg — not a crop-level lie, and far below Wheeler’s gram-scale dry mass. The identity is algebraic (the same constants in `units.py`), so a correct D3 delta should pass at ~1e-15 relative. 1e-9 is loose enough not to false-fail, tight enough to catch a milligram-scale posting bug. **Keep 1e-9 per step, including the mixed mol comparisons.** 1e-9 mol N is 14 ng; still below any logistics quantity.

`1e-12` is a reasonable “is this transfer covered” epsilon on a *single* posting when the tank is 1–10 kg. It is not a 30-day identity. float64 ulp at 10 kg is ~2e-15; at 100 kg ~1e-14. Hundreds of hourly subtracts of transpiration from a tens-of-kg tank can accumulate to 1e-12–1e-11 without a conservation bug. A 30-day test that demands `abs(water_identity) < 1e-12` will eventually fail a correct ledger. Element moles are smaller and safer; water kg is the problem.

**Replacement for crop-length identities (hour 0 to harvest, including 30-day runs):**

```text
water_kg, structural_kg:  abs(residual) <= 1e-9
element_mol, co2_mol, o2_mol:  abs(residual) <= 1e-9
```

Optional equivalent that will not bite a 200 kg facility tank later:

```text
abs(residual) <= max(1e-9, 1e-12 * n_steps * max(1.0, abs(scale)))
```

where `scale` is the largest pool in that identity (tank water, or total moles of that element).

Keep ledger overdraft at 1e-12 for one transfer, but D4 must treat a delta that asks for `available + 5e-13` as a rounding case, not a player-visible overdraft. Do not tighten stoichiometry to 1e-12; it adds no science and couples kg and mol to an epsilon below a 30-day ulp.

**Related frozen-checker issue (reproducibility, not tolerance width):** `check_harvest_conserves` uses exact `!=` on `thermal_time_deg_h` and `permanent_leaf_damage_fraction`. In-memory harvest is fine. JSON save/load of those floats can trip the checker without a mass leak. D7 must either harvest in memory or compare those two fields with a small tolerance after deserialize. **acceptable-for-phase-A** for in-memory tests; **must-fix-before-tomato** if harvest is asserted after a round-trip save.

---

## 6. Smallest acceptance checks beyond “the checker returns”

`check_plant_delta` only proves one delta is internally CH2O-legal: net structure, `water_fixed_kg`, and O2 match CO2; transpiration and stress do not go negative; elements are known and non-negative. `check_harvest_conserves` only proves one harvest split. Neither sees the ledger. Brief §5.5 and §14.3 care about inventories.

Use the frozen account names in `sim/watney_sim/accounts.py`. Run these on a no-dose hour, on a dose hour, on a pump-off hour, and on a 30-day closed run. Tolerances: §5 (1e-9 at crop length, not 1e-12).

**W — water.** After any closed step with no water dose:

```text
Δ( sol.{sys}.water_kg + Σ plant.{p}.water_kg + atm.condensate_kg ) + Σ water_fixed_kg == 0
```

and, while Phase A does not return condensate:

```text
Δ(atm.condensate_kg) == Σ water_transpired_kg
```

`water_fixed_kg` uses the delta sign (negative when respiration consumes CH2O and returns water). Tissue refill and wilt-shrink are inside the three-pool sum, not inside `water_fixed_kg`.

**C — carbon.**

```text
Δ(atm.co2_mol) + Δ( Σ (leaf_kg+root_kg+stem_kg) + harvest.structural_kg ) / CH2O_MOLAR_MASS_KG == 0
```

Zero PAR and zero maintenance: structural gain is 0 (brief §14.3). Zero PAR with maintenance: structural falls, `atm.co2_mol` rises.

**O — oxygen pair (Phase A).**

```text
Δ(atm.o2_mol) == -Δ(atm.co2_mol)
```

This is the same identity as the checker, posted. A legal delta that D4 fails to transfer would pass `check_plant_delta` and fail here.

**E — each of N, P, K, Ca, Mg, S, Fe.**

```text
Δ( sol.{sys}.{E}_mol + Σ plant.{p}.{E}_mol + harvest.{E}_mol ) == dose_{E}
```

`dose_{E} = 0` on a closed step. For N on an acid dose, `dose_N` includes `acid_N_mol_per_mol_H * acid_H_mol` plus any explicit N dose. Import accounts created with `set_initial(..., reason="boundary-dose")` then `transfer` must raise the three-pool sum by exactly that dose, not by a second silent source.

**H — harvest.** `check_harvest_conserves` plus the ledger: the drop in plant structure, plant water, and each plant element equals the rise in `harvest.structural_kg`, `harvest.water_kg`, `harvest.{E}_mol`. Thermal time and damage do not change.

**P — pump-off / no spontaneous refill.** Pump off: all `element_mol` on the delta are 0, `water_transpired_kg` is 0, solution water and elements do not increase. Brief §14.3: no unaccounted reservoir refill.

That is eight identities (W, condensate, C, O, seven elements as one family, H, pump-off). It is the smallest set that shows the brief’s pools are conserved, not merely that a dataclass is well-formed. Do not add an EC identity. Do not add a pH identity. Do not add salt-mass or nitrate-oxygen identities until those quantities exist as accounts.

---

## Label table

| Topic | Label | Engineer action |
| --- | --- | --- |
| CH2O identity for hourly lettuce | acceptable-for-phase-A | Keep; do not fork a second assimilation equation |
| Protein / reduced N | acceptable-for-phase-A as a labeled gap | Do not report protein or life-support O2 from these accounts |
| Nitrate oxygen | acceptable-for-phase-A as a labeled gap | Do not equate elemental mass with fertilizer salt mass |
| Ash beside structure | acceptable-for-phase-A | Never label `structural_kg` as oven-dry |
| Fresh-mass / turgor ratio | acceptable-for-phase-A | Never label `structural_kg` as a head; fresh = water + structure (+ minerals if you say so) |
| One-hour dilution | acceptable-for-phase-A for 30-day lettuce | Do not read an empty-tank hour as “N-free growth”; tomato fruit Ca is a later organ-pool problem |
| Ship crude pH, EC unavailable | acceptable-for-phase-A | Yes. Limitations sentence in §3 |
| Pressurized Earth-normal cabin | acceptable-for-phase-A | Correct vs open Mars; setpoint RH still posts condensate |
| 1e-9 per-step stoichiometry | acceptable-for-phase-A | Keep |
| 1e-12 as 30-day identity | must-fix-before-tomato | Use 1e-9 kg / 1e-9 mol for crop-length residuals |
| Checks in §6, not checker-only | acceptable-for-phase-A as the gate | D4 unit tests + D7 30-day run |
| Harvest exact-equality after JSON | must-fix-before-tomato if save/load harvest is tested | Compare thermal time and damage with a tolerance after deserialize |

---

## What this review is not

- Not a new growth model, RUE, or carbon-fraction fit.
- Not a pH speciation or EC formula.
- Not a reduced-pressure greenhouse design.
- Tests were not run; this is review only.
- S1/S2 parameter files were not in the tree when this was written; the identities above do not depend on their numeric values, only on posting them through the frozen accounts.
