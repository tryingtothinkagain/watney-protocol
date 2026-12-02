# Phase A NFT solution chemistry

**File this note supports:** `sim/data/solutions/half_hoagland.json`  
**Identity of the recipe:** NASA Biomass Production Chamber (BPC) **modified ½-strength Hoagland / Arnon**. It is **not** a hybrid of two ion tables and **not** Cornell’s pond formula.

Macros (N, P, K, Ca, Mg, S) are half of Hoagland and Arnon 1950 Circular 347 **Solution 1** (nitrate-only; no ammonium). Iron is the BPC working value **60 µM Fe** (chelate), not the 1950 ferric-tartrate drop. pH, acid, and the EC *operating target* are Wheeler 2020. Electrical conductivity is **not** a Phase A state variable.

---

## 1. What this file is, and what it is not

| Claim | Verdict |
| --- | --- |
| Half of Hoagland & Arnon 1950 Solution 1 macros | **Yes** — 7.5 mM N, 0.5 mM P, 3.0 mM K, 2.5 mM Ca, 1.0 mM Mg, 1.0 mM S |
| NASA BPC modified ½ Hoagland working solution | **Yes** — same macros, Fe 60 µM, nitrate-only N, pH 5.8, EC setpoint 1.2 dS m⁻¹, acid 0.4 M HNO₃ |
| BVAD 2022 Table 4-94 copied as g/L | **No** — see §6. The table’s g/L column is internally inconsistent with its meq/L column for ions with \|valence\| ≠ 1 |
| BVAD 2022 Table 4-95 (replenishment) as the fill | **No** — that is a concentrate (tens of mM), not the tank |
| Cornell CEA lettuce pond recipe | **No** — comparison only (§7) |
| Full-strength Hoagland | **No** |

Wheeler 2020 (library PDF, Materials and Methods, p. 7 of the TM):

> All plants were grown hydroponically using a recirculating nutrient film technique (NFT) with a modified ½ strength Hoagland / Arnon solution (Wheeler et al., 1999). … Nutrient solution electrical conductivity was controlled 1.2 dS m⁻¹ with additions of concentrated stock solutions. Solution pH was controlled to 5.8 using automatic additions of 0.4 M nitric acid.

The 2020 TM does **not** list millimolar concentrations. Those are in Wheeler et al. 2008 (*Adv. Space Res.* 41:706–713), which restates the BPC starting solution and cites Wheeler et al. 1999 (*Acta Hort.* 481:655–661):

> 7.5 mM N, 3.0 mM K, 0.5 mM P, 2.5 mM Ca, 1.0 mM Mg, 1.0 mM S, 60 µM Fe, 7.4 µM Mn, 0.96 µM Zn, 1.04 µM Cu, 7.13 µM B, and 0.01 µM Mo.

That millimolar list is what went into the JSON. Phase A tracks N, P, K, Ca, Mg, S, Fe only (`watney_sim.units.ELEMENTS`). B, Mn, Zn, Cu, Mo are not state.

---

## 2. Hoagland and Arnon 1950 Solution 1 (open-access parent)

Hoagland, D. R. & Arnon, D. I. (1950). *The water-culture method for growing plants without soil.* California Agricultural Experiment Station Circular 347 (revised). https://archive.org/details/watercultureme3450hoag

Solution 1 (nitrate-only, the parent NASA chose because BPC N is nitrate-only and pH therefore rises):

| 1 M stock | mL per litre of full-strength working solution | mmol L⁻¹ salt |
| --- | ---: | ---: |
| KH₂PO₄ | 1 | 1 |
| KNO₃ | 5 | 5 |
| Ca(NO₃)₂·4H₂O | 5 | 5 |
| MgSO₄·7H₂O | 2 | 2 |

Element moles in **full** Solution 1: N 15 mM, P 1 mM, K 6 mM, Ca 5 mM, Mg 2 mM, S 2 mM.  
**Half** of that is exactly the BPC macro list above.

Solution 2 replaces KH₂PO₄ with NH₄H₂PO₄ and is **not** used: Wheeler 2020 states nitrate was the sole nitrogen source, so pH rises and acid is a real consumable (Trelease & Trelease 1935, cited in the TM).

Original 1950 iron was ~1 mL L⁻¹ of 0.5% ferric tartrate (~1 mg Fe L⁻¹). BPC used a chelate at **60 µM Fe** (3.35 mg L⁻¹). That is the NASA modification on iron, not a second macro recipe.

---

## 3. Working concentrations (mol element L⁻¹)

JSON stores **moles of element per litre**, not milliequivalents and not mg L⁻¹. Opening tank moles are `conc × initial_volume_L`. Opening water is `initial_volume_L × density_kg_per_L`.

Atomic weights in the mg L⁻¹ column are those in `sim/watney_sim/units.py` (standard atomic weights used by the kernel).

| Element | mol L⁻¹ | mmol L⁻¹ | mg L⁻¹ | meq L⁻¹ (ion as written) | JSON class |
| --- | ---: | ---: | ---: | ---: | --- |
| N (as NO₃⁻) | 0.0075 | 7.5 | 105.05 | 7.5 (z = −1) | NASA-design-value |
| P (as H₂PO₄⁻) | 0.0005 | 0.5 | 15.49 | 0.5 (z = −1) | NASA-design-value |
| K (as K⁺) | 0.003 | 3.0 | 117.29 | 3.0 (z = +1) | NASA-design-value |
| Ca (as Ca²⁺) | 0.0025 | 2.5 | 100.20 | 5.0 (z = +2) | NASA-design-value |
| Mg (as Mg²⁺) | 0.001 | 1.0 | 24.31 | 2.0 (z = +2) | NASA-design-value |
| S (as SO₄²⁻) | 0.001 | 1.0 | 32.07 | 2.0 (z = −2) | NASA-design-value |
| Fe (chelate) | 6.0e−5 | 0.060 | 3.35 | — | NASA-design-value |

Charge check on macros, treating P as H₂PO₄⁻ at pH 5.8: cations 3.0 + 5.0 + 2.0 = 10.0 meq L⁻¹; anions 7.5 + 0.5 + 2.0 = 10.0 meq L⁻¹. Chelated Fe and the BPC micronutrient chlorides (MnCl₂ etc.) sit outside that identity; they are not Phase A accounts.

---

## 4. Bench-scale volume (not a 20 m² chamber)

BPC architecture (Wheeler 2020): 20 m² on four shelves, 16 trapezoidal trays per shelf (0.31 m² each), **one pump and one reservoir per 5 m² shelf**, gravity return. Lettuce at 19.2 plants m⁻² (six per tray). Copying a shelf tank into Phase A would be the wrong scale.

Phase A is **three lettuce plants**. At the BPC density they occupy 3 / 19.2 = **0.156 m²**.

JSON `initial_volume_L` = **10 L**.

Why 10 L, not 200 L and not 1 L:

- NFT hold-up in the channel itself is a thin film (order 1 L for a short gutter). Almost all volume is the sump.
- K-State MF1169 (library) quotes a commercial tomato NFT module of 12,000 plants in 3,963 gal, about **1.25 L plant⁻¹**. Three plants at that lean commercial ratio would be ~4 L. That is too stiff for an hourly pH toy: one day’s nitrate uptake would swing pH off the map.
- A 10 L opaque carboy is a normal bench NFT sump (~3.3 L plant⁻¹). Cycle-average lettuce water use is ~2 L m⁻² d⁻¹ (Wheeler 2020 Table 2), so three plants transpire ~0.3 L d⁻¹ — about 3% of tank volume per day. Concentration and pH drift are visible over days, not over a single hour.
- N inventory: 7.5 mmol L⁻¹ × 10 L = 0.075 mol N. Tissue N at ~4% of 6.2 g dw m⁻² d⁻¹ (Wheeler 2020 Table 2 lettuce) is ~18 mmol N m⁻² d⁻¹, or ~2.8 mmol d⁻¹ for 0.156 m². The 10 L fill holds on the order of three weeks of N without replenishment, which is the right order for a 28–30 day BPC lettuce crop with some EC top-up.

Class: `approximation`. Sensitivity band if someone resizes the rig: **5–20 L** for three plants. Below ~5 L the linear pH coefficients in §8 are wrong. Above ~20 L the player will not see drawdown on a 30-day run.

---

## 5. Temperature, pH setpoint, dissolved oxygen, density

| Key | Value | Class | Source |
| --- | ---: | --- | --- |
| `initial_temp_C` | 23 | NASA-design-value | Wheeler 2020: lettuce “temperatures were maintained at a constant 23°C”. BVAD 2022 Table 4-89 lists lettuce nutrient-solution temperature 23°C. |
| `initial_ph` | 5.8 | NASA-design-value | Wheeler 2020 pH control setpoint. Cornell CEA handbook independently calls 5.8 optimum for lettuce (acceptable 5.6–6.0). |
| `initial_dissolved_o2_mg_L` | 8.0 | extension-practice | BPC papers do not publish a DO setpoint. Cornell CEA: maintain ~8 mg L⁻¹ (band 7–10); growth holds down to 4 mg L⁻¹; visible stress near 3; crop failure below 3. Air-saturated water at 23°C is ~8.3 mg L⁻¹; flowing NFT sits near that when the pump is on. |
| `density_kg_per_L` | 1.0 | approximation | Contract expectation. Half-Hoagland TDS is ~0.4 g L⁻¹, so true density is ~1.0004 kg L⁻¹ at 23°C; 1.0 is the bookkeeping value. Pure water at 23°C is 0.9975 kg L⁻¹. Band 0.997–1.002. |

Acid stock in the BPC was **0.4 M HNO₃** (Wheeler 2020). JSON `acid_N_mol_per_mol_H` = **1**: one mole of nitric acid contributes one mole of H⁺ and one mole of N. That is stoichiometry of HNO₃, class `NASA-design-value` because the BPC acid is nitric, not phosphoric or sulfuric.

---

## 6. BVAD Tables 4-94 and 4-95 (located; not used as the fill)

BVAD 2022 (library PDF, biomass-production section, document pp. 177–178):

- **Table 4-94** — Composition of *initial* nutrient solution, citing Wheeler et al. 1996.
- **Table 4-95** — Composition of *replenishment* nutrient solution, citing Wheeler et al. 1997.

Table 4-95 is a **stock**, not a working solution (nitrate 75 meq L⁻¹, potassium 68 meq L⁻¹). Using it as `conc_*` would over-fertilize by roughly an order of magnitude.

Table 4-94 is the initial fill, but the published g/L (element) column **double-applies valence** for Ca, Mg, SO₄, and PO₄ (g L⁻¹ ≈ meq × atomic weight × |z| / 1000 instead of meq × AW / |z| / 1000). That would read as full-strength Ca/Mg/S and 1.5 mM P, which is **not** half-Hoagland and would not sit at EC 1.2 dS m⁻¹. The 2002 BVAD ancestor (JSC-47804 Table 4.2.12) already shows Ca listed as 2.5 with elemental g/L 0.2004 — 2.5 mM Ca is 0.100 g L⁻¹, 2.5 meq L⁻¹ is 0.050 g L⁻¹; 0.2004 g L⁻¹ is 5.0 mM. The millimolar list in Wheeler 2008 is the one that (a) matches half of Circular 347 Solution 1, (b) matches the 1.2 dS m⁻¹ operating target, and (c) is what Wheeler 2020 is referring to as “modified ½ Hoagland / Arnon”. When the note and a PDF table disagree, the contract says the PDF wins: here two PDFs disagree, so the explicit millimolar BPC list plus the 1950 parent recipe win over the broken g/L column.

---

## 7. Cornell CEA lettuce (comparison only)

Cornell CEA *Hydroponic Lettuce Handbook* appendix (library PDF): pond working solution N 8.9 mM, P 1.0, K 5.5, Ca 2.1, Mg 1.0, S 1.1, Fe 16.8 µM; EC 1150–1250 µS cm⁻¹ above source water; pH 5.8; DO 7–8 mg L⁻¹. Same order of magnitude as BPC, higher K and P, lower Fe. Phase A does **not** use it. It is the source for the DO number, because NASA did not publish one.

---

## 8. Crude pH drift (`ph_rise_per_mol_N`, `ph_drop_per_mol_H`)

Contract update (Phase A, after a plant step, clamp 0–14):

```
ph += ph_rise_per_mol_N * nitrogen_uptake_mol
ph -= ph_drop_per_mol_H * acid_H_mol
```

There is **no volume in that formula**. The coefficients are therefore extensive: they belong to **this 10 L fill**, not to a 1 L intensive buffer capacity. If D4 later changes tank volume, rescale both coefficients as `× (10 L / V)`.

These two numbers are **gaps**. No BPC paper gives ΔpH per mole N in an uncontrolled tank; they controlled pH to 5.8.

**Best estimate**

1. Nitrate-only nutrition alkalinizes (Trelease & Trelease 1935; Wheeler 2020). If every nitrate taken up were balanced by OH⁻ efflux and no cations were taken up, 1 mol N → 1 mol OH⁻. Real lettuce also takes up K⁺, Ca²⁺, Mg²⁺. Wheeler 2020 Table 2 lettuce: acid 6.1 mmol H⁺ m⁻² d⁻¹ versus a tissue-N estimate ~18 mmol N m⁻² d⁻¹, so **net ~0.34 mol H⁺ per mol N** at BPC. That is the ratio the two coefficients should reproduce at steady pH: `ph_rise / ph_drop ≈ 0.34`.
2. Phosphate buffering in 0.5 mM P at pH 5.8 is weak (Van Slyke β ≈ 4×10⁻⁵ mol L⁻¹ per pH). In 10 L that is ~4×10⁻⁴ mol per pH unit — enough to make a linear model explode if we used 1:1 OH:N. Open NFT also exchanges CO₂ with air, which is extra buffer the Phase A formula does not have.
3. Game-scale target: three plants, ~2.8 mmol N d⁻¹, should raise pH on the order of **0.2 unit per day** without acid (noticeable over a week, not a 14-to-0 spike in one hour). That gives `ph_rise_per_mol_N ≈ 0.2 / 0.0028 ≈ 70`. Rounded to **80 pH units per mol N**. Then `ph_drop_per_mol_H = 80 / 0.34 ≈ **240** pH units per mol H`.

JSON:

- `ph_rise_per_mol_N` = 80, class `gap`, sensitivity **20–250**
- `ph_drop_per_mol_H` = 240, class `gap`, sensitivity **60–800**

A 1 mmol HNO₃ dose (2.5 mL of the BPC 0.4 M stock) drops pH by 0.24 in this 10 L tank. Three plants at the BPC acid rate need ~1 mmol H⁺ d⁻¹, about 2.5 mL d⁻¹ of 0.4 M acid — the same order as Wheeler 2020 Table 2 scaled to 0.156 m².

This is a toy. It does not know carbonate, it is not electroneutral, and it will mislead if the tank is resized without rescaling.

---

## 9. Electrical conductivity is an observation, not a state

Phase A contract §4: *EC is not a conserved state. Do not invent an EC number. Report it as unavailable until a sourced formula exists.*

JSON has **no** `ec` key. Reasons:

- EC is a colligative electrical property of all ions, including Na, Cl, HCO₃⁻, micronutrients, and whatever the player dumps. Tracking seven element moles does not determine it.
- A linear “EC from N+K+Ca” fit would be an unvalidated fixture. Production data cannot ship that class.
- BPC **operated** at 1.2 dS m⁻¹ by adding concentrated stock when EC fell. That is a control target, not a conserved inventory. Cite it as context: Wheeler 2020, 1.2 dS m⁻¹. Half-Hoagland in RO water is typically ~1.0–1.3 dS m⁻¹; Cornell’s lettuce feed is 1.15–1.25 dS m⁻¹ above source water. The 1.2 number is why this recipe is half-strength rather than full Hoagland (~2 dS m⁻¹).

The player-facing meter in a later phase should be a sourced function of ionic strength, temperature, and (if we ever add them) Na and Cl. Until then the honest output is “EC unavailable”.

---

## 10. What the opening tank contains (10 L)

| Account | Opening |
| --- | ---: |
| Water | 10.0 kg |
| N | 0.075 mol |
| P | 0.005 mol |
| K | 0.030 mol |
| Ca | 0.025 mol |
| Mg | 0.010 mol |
| S | 0.010 mol |
| Fe | 6.0×10⁻⁴ mol |

Elemental mineral mass (`watney_sim.units.mineral_mass_kg`) is about 4.0 g — salt mass would be higher (nitrates, sulphates, chelate). Phase A tracks elemental moles, not salt mass.

---

## 11. Provenance map for every required key

| Key | Value | Unit | Class | One-line source |
| --- | ---: | --- | --- | --- |
| initial_volume_L | 10 | L | approximation | Bench NFT for 3 lettuce; §4 |
| initial_temp_C | 23 | degC | NASA-design-value | Wheeler 2020 lettuce 23°C |
| initial_ph | 5.8 | pH | NASA-design-value | Wheeler 2020 pH 5.8 |
| initial_dissolved_o2_mg_L | 8.0 | mg/L | extension-practice | Cornell CEA 7–10 mg L⁻¹; BPC unpublished |
| density_kg_per_L | 1.0 | kg/L | approximation | Dilute aqueous; contract default |
| conc_N_mol_per_L | 0.0075 | mol/L | NASA-design-value | Wheeler 2008 7.5 mM N = ½ Hoagland 1950 Sol. 1 |
| conc_P_mol_per_L | 0.0005 | mol/L | NASA-design-value | Wheeler 2008 0.5 mM P |
| conc_K_mol_per_L | 0.003 | mol/L | NASA-design-value | Wheeler 2008 3.0 mM K |
| conc_Ca_mol_per_L | 0.0025 | mol/L | NASA-design-value | Wheeler 2008 2.5 mM Ca |
| conc_Mg_mol_per_L | 0.001 | mol/L | NASA-design-value | Wheeler 2008 1.0 mM Mg |
| conc_S_mol_per_L | 0.001 | mol/L | NASA-design-value | Wheeler 2008 1.0 mM S |
| conc_Fe_mol_per_L | 6.0e-5 | mol/L | NASA-design-value | Wheeler 2008 60 µM Fe (BPC modification) |
| ph_rise_per_mol_N | 80 | pH/mol | gap | §8; 10 L tank; range 20–250 |
| ph_drop_per_mol_H | 240 | pH/mol | gap | §8; 10 L tank; range 60–800 |
| acid_N_mol_per_mol_H | 1 | mol/mol | NASA-design-value | HNO₃; Wheeler 2020 0.4 M nitric acid |

---

## 12. Gaps a later phase should close

- Source a volume-explicit buffer model (phosphate + open-system carbonate) so pH coefficients are not tank-size magic numbers.
- Source EC = f(ions, T) and then a player-visible meter. Do not back-calculate EC from the seven moles with an invented slope.
- Publish or find BPC reservoir volumes per shelf; the 10 L bench choice is not a NASA number.
- Find a BPC dissolved-oxygen log. Cornell 8 mg L⁻¹ is practice, not Kennedy data.
- Micronutrients (B, Mn, Zn, Cu, Mo) and Na/Cl dump chemistry when the player starts recycling urine or condensate that has been through the wrong bed.
- Oxygen atoms inside nitrate remain a known conservation gap (contract §4). This recipe does not try to fix them.
