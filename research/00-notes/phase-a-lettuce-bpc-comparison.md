# Phase A lettuce vs NASA BPC productivity

**Date:** 2026-11-01
**Author:** S7 lettuce physiologist
**Status:** Comparison only. Code, JSON, tests, brief, catalog, and D-014 were not edited. No coefficient was retuned. Tomato stays closed.
**Model:** `0.1.0-phase-a`

S4 asked whether the production 30-day structural rate of 2.35 g m⁻² d⁻¹ versus Wheeler 2020 6–8 (typical 6.2) is the right comparison, or whether the gap is mostly an unfair protocol (1 mg seedling on a fixed BPC cell versus a transplanted chamber crop) versus the growth equation (respiration, incomplete cover). This note answers that. It does not invent a new target.

---

## Band and protocol already in the physiology note

From `research/00-notes/phase-a-lettuce-physiology.md` (Wheeler 2020 NASA/TM-20205008832, PDF wins over the working extract):

- Lettuce productivity **6–8 g m⁻² d⁻¹** dry, typical **6.2** (p. 9 and Table 2). Context only in that table; this is the band P2 and S4 used.
- Best RUE **0.46 g total DM mol⁻¹ PAR**, calculated on the **planted area from sowing to harvest (no nursery)**. JSON stores 0.00046 kg structural mol⁻¹. MEC BCF 0.40 makes CH2O-equivalent numerically equal to reported dry mass.
- The **0.80 g mol⁻¹** nursery-then-transplant figure is **not** used: Phase A plants occupy `footprint_m2` from emergence.
- Wheeler p. 11: a large portion of the lettuce cycle is incomplete cover (the same sentence that justifies the low 2.1 L m⁻² d⁻¹ water use).
- `initial_structural_kg` = 1×10⁻⁶ kg (1 mg thousand-seed mass). Caveat: “Emerged seedling, not an 11-day Cornell transplant.” The note **does not state a transplant mass**. This comparison does not invent one.
- BPC lettuce was germinated on nylon wicks, covered 3 d, **thinned to 19.2 plants m⁻² at 9 d**, harvested 28 or 30 d after planting, 16/8 at ~300 µmol m⁻² s⁻¹, 23 °C. Thinning mass is not in the physiology note.

Fresh mass is not the comparison. Structural CH2O-equivalent is.

---

## 30-day production bench (reproduced)

Same cabin and stepper as `sim/tests/test_bench.py` `test_thirty_day_crop_stays_closed`: `create_plant`, `build_rig`, `step_nft`, seeds 1/2/3, PAR 3.0×10⁻⁴ mol m⁻² s⁻¹, 24 h, `co2_mol=5.0`, `o2_mol=400.0`, `pressure_Pa=101325.0`, `air_volume_m3=50.0`, `relative_humidity=0.70`. Production `lettuce.json` and `half_hoagland.json`. Temp script deleted.

| Hour | Structural kg (3 plants) | Mean intercepted fraction |
| ---: | ---: | ---: |
| 0 | 3.00×10⁻⁶ | 0.00066 |
| 240 (day 10) | 8.42×10⁻⁵ | 0.018 |
| 480 (day 20) | 1.950×10⁻³ | 0.331 |
| 600 (day 25) | 5.625×10⁻³ | 0.663 |
| 720 (day 30) | **0.011000521248121266** | 0.882 |

Footprint 0.052083 m² × 3 = 0.156249 m².

```
11.000521248121266 g / 0.156249 m² / 30 d = 2.347 g m⁻² d⁻¹
```

Rounded **2.35 g m⁻² d⁻¹**, matching P2. Opening 3 mg is 0.03% of harvest mass. Cycle-mean intercepted fraction **0.26**. All three plants `harvestable` at hour 720. Factor versus 6.2 is **2.6×** (2.35/6.2 = 0.379). Outside 6–8.

The bench is already generous versus BPC lighting: 24 h × 300 µmol m⁻² s⁻¹ = **25.92 mol m⁻² d⁻¹**, not BPC 16/8 at **17.3 mol m⁻² d⁻¹**. Temperature 23 °C is on the 20–24 °C plateau.

---

## Full-cover ceiling (arithmetic only; not a patch)

JSON `rue_kg_structural_per_mol_par` = 0.00046, PAR 300 µmol m⁻² s⁻¹, 24 h, intercepted fraction = 1, then JSON `growth_resp_fraction` 0.25. From `lettuce.py`: `net_assim = gross × (1 − growth_resp_fraction)`; maintenance is a separate term.

```
incident PAR     = 3.0e-4 mol m⁻² s⁻¹ × 86400 s = 25.92 mol m⁻² d⁻¹
gross            = 0.00046 × 25.92 = 11.9232 g m⁻² d⁻¹
after growth resp = 11.9232 × 0.75 = 8.9424 g m⁻² d⁻¹
```

**Full-cover ceiling = 8.94 g m⁻² d⁻¹.** That is above 6.2 and above the 8 g m⁻² d⁻¹ band ceiling. The JSON RUE after growth respiration can exceed the BPC band at closed canopy under this 24 h bench. The 2.35 miss is therefore not a closed-canopy coefficient cap.

Maintenance (`maintenance_kg_per_kg_per_hour` = 0.001) is 2.4% of standing mass per day. At hour 720 that is 1.69 g m⁻² d⁻¹; 8.94 − 1.69 = 7.25, still inside 6–8. Maintenance is not the dominant term.

At BPC 17.3 mol m⁻² d⁻¹ the same ceiling would be 0.00046 × 17.3 × 0.75 = **5.97 g m⁻² d⁻¹**, just under typical 6.2. Extra respiration on an already-net NASA RUE would sit on the floor even at full cover under BPC light. The production bench is 24 h, so that is context, not the ceiling used below.

---

## Last 10 days (counterfactual; not a protocol)

When cover is higher:

| Window | Structural rate |
| --- | ---: |
| Days 0–10 | 0.052 g m⁻² d⁻¹ |
| Days 10–20 | 1.19 g m⁻² d⁻¹ |
| Days 20–30 | **5.79 g m⁻² d⁻¹** |
| Days 25–30 | 6.88 g m⁻² d⁻¹ |

Last-10-day 5.79 is still **below 6**. Last-5-day 6.88 is inside 6–8, but only on 24 h light with mean interception already 0.66–0.88. Scaled to BPC 17.3 mol m⁻² d⁻¹ it would be 6.88 × 17.3/25.92 = 4.59, still below 6. Wheeler’s 6–8 is a sowing-to-harvest planted-area average that **includes** the incomplete-cover period (physiology note / Wheeler p. 11). A late-window rate is not a sourced revision of that band.

---

## Protocol (seedling vs transplant) is not the fairer figure

BPC 6–8 and RUE 0.46 are the **direct-seeded, same-spacing-from-planting-to-harvest** numbers. The 0.80 nursery-then-transplant hypothetical is the protocol the physiology note refused. Comparing a 1 mg seedling on `footprint_m2` for 30 days to 6–8 is the comparison Wheeler published, not an accidental mismatch against a transplanted crop.

The physiology note is **silent on a transplant mass** and silent on a day-9 thinning mass. BPC did thin at 9 d, so remaining plants were older than 1 mg when they received the 0.052 m² cell. That is a real difference. Without a sourced mass it cannot be turned into a revised productivity. Last-10-day 5.79 — the closest number this tree can make without inventing a transplant — is still outside 6–8.

---

## Equation: planted-area RUE on intercepted PAR, then 0.25 growth respiration

`lettuce.py` multiplies JSON RUE by intercepted PAR (`1 − exp(−k·LAI)`), then by `(1 − 0.25)`. Wheeler 0.46 is already net dry mass per **incident** mol on planted area, sowing to harvest, incomplete cover included.

Paper identity, not a patch:

```
8.94 g m⁻² d⁻¹ × cycle-mean interception 0.26 ≈ 2.29 g m⁻² d⁻¹
```

That matches the reproduced 2.35 (CO2 multiplier on this cabin is above 1; maintenance and trait CVs move the last 0.06). Incomplete cover is counted in the NASA figure **and** in Beer’s law. Growth respiration is counted in the NASA figure **and** subtracted again. Those two equation choices, not a missing transplant, produce the factor of about 2.6 versus 6.2.

Do not silently edit `rue_kg_structural_per_mol_par`. A sourced change that applied 0.46 to incident PAR, or that stopped subtracting 0.25 from a net RUE, would be a later decision. This ticket does not make it.

D-014 remains in effect. This note does not withdraw it.

---

## Comparison verdict

COMPARISON STANDS: the 30-day structural rate is the right figure, and it is outside the BPC band. Dominant reason is the growth equation, not an unfair transplant protocol: reproduced 2.35 g m⁻² d⁻¹ (2.347) versus 6–8 typical 6.2; full-cover ceiling after JSON growth respiration is 8.94 g m⁻² d⁻¹; cycle-mean interception 0.26; last-10-day rate 5.79 still below 6. Wheeler 0.46 is planted-area sowing-to-harvest and is applied here to intercepted PAR, then ×0.75. The physiology note is silent on transplant mass and does not use 0.80.
