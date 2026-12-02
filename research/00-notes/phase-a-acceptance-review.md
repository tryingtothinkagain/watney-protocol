# Phase A acceptance review (S4)

**Date:** 2026-11-01
**Author:** S4 science reviewer
**Status:** Review only. Code, JSON, tests, brief, catalog, and `research/README.md` were not edited. RUE and pH were not retuned. Tomato was not opened.
**Model:** `0.1.0-phase-a`
**Scope:** Two separate judgments on the integrated lettuce NFT run, then each Phase A gate stated on its own. This note does not collapse conservation and yield.

Inputs: `docs/TASKS.md` Wave 2, `docs/decisions/D-009-conservation-tolerances.md`, `docs/decisions/D-014-tomato-stays-closed.md`, `research/00-notes/phase-a-provenance.md`, `research/00-notes/phase-a-conservation-review.md`, `research/00-notes/phase-a-lettuce-physiology.md`, `docs/handoffs/D7-acceptance.md`, brief §15 Phase A gate, `sim/tests/test_acceptance.py` (read, not edited).

---

## Conservation

**Resource-accounting contradiction: no.**

The integrated 30-day lettuce NFT crop does not leak the named Phase A pools at the crop-length tolerances in D-009. A conservation pass is not a yield pass.

D-009, not 1e-12, is the crop-length rule: `1e-9` kg for water and structural mass, `1e-9` mol for CO2, O2, and each element. Single-transfer slack stays `1e-12`. S3 objected to using `1e-12` as a 30-day identity (`research/00-notes/phase-a-conservation-review.md` §5). D-009 accepted that objection. `sim/tests/test_bench.py` `test_thirty_day_crop_stays_closed` uses `TOL = 1e-9` on the named ledger identities, not `1e-12`. That test resolved the tolerance objection. It does not retract S3’s other labels.

What the 30-day bench actually closed, hour 0 to hour 720, three plants, production `lettuce.json` and `half_hoagland.json`, PAR `3.0e-4` mol m⁻² s⁻¹:

- Water: `Δ(solution + tissue + condensate) + water_fixed_kg = 0` at `1e-9` kg. `water_fixed_kg` is the CH2O stoichiometric water, the only H2O that leaves those three pools.
- Carbon: structural gain equals cabin CO2 removed times `CH2O_MOLAR_MASS_KG` at `1e-9` kg.
- Elements N, P, K, Ca, Mg, S, Fe: tank + plant + harvest sums unchanged on a no-dose crop at `1e-9` mol.
- `ledger.assert_nonnegative()` held. Structural mass stayed non-negative. pH stayed in (0, 14).

S3 also said checker-pass is not mass conservation (`check_plant_delta` does not see `sol.*`, `atm.*`, or `harvest.*`). The 30-day test posts through D4 and asserts the ledger identities above. That is the §6 W / C / E set for a closed crop. It is not a new identity.

D7 (`sim/tests/test_acceptance.py`, this review’s run: `Ran 12 tests in 0.920s` then `OK (skipped=1)`) does not re-sum the 720-hour water identity. It does show, at `1e-9`:

- 48 h lit production: tank N decrease equals plant N increase; plant N matches the plant N ledger accounts.
- 48 h water: solution water falls, `atm.condensate_kg` rises, no spontaneous refill, nonnegative ledger.
- Zero PAR 24 h: total structural kg does not rise.
- Mid-crop JSON restore, then six more hours: total structural kg agrees at `1e-9`; plant ids and trait seeds match.

S3 objections this review does **not** contradict:

- The CH2O identity is still a closed bookkeeping rule, not a tissue-composition model. Structural kilograms are not protein, oven-dry mass, a fresh head, fertilizer-salt mass, or cabin oxygen yield of real lettuce. Those are labeled Phase A boundaries (S3 §2–3; D-009 limitations sentence). They are not crop-length leaks of the named pools.
- Nitrate oxygen is still omitted from water and mineral mass. That remains a labeled mass-basis gap. D7 did not invent an oxygen-in-nitrate account, and this review does not treat the omission as a failed identity.
- Ash sits beside structure. The 30-day closed crop does not relabel `structural_kg` as 70 °C oven-dry.
- One-hour tissue dilution remains conservation-legal for a 30-day lettuce (S3 §2). The production run still had `nutrient_multiplier` 1.0 at harvest (provenance); dilution was not the limiter.
- Crude pH and unavailable EC may still ship as labeled. pH is nitrate/acid drift and does not change uptake (D-009; provenance pH 5.8 → 9.05 with multiplier 1.0). That is not a conservation bug.
- Pressurized Earth-normal cabin remains the correct Phase A boundary versus open Mars.

S3 §6 O (crop-length `Δ atm.o2_mol == −Δ atm.co2_mol`) is **not** asserted in `test_thirty_day_crop_stays_closed`. D4 posts both gases (`nft.py`); `tests.test_nft.NftTests.test_co2_and_o2_move_with_the_delta` checks the pair on a scripted step. Missing a 720-hour O2 residual is a coverage gap, not a measured contradiction. This review does not claim the O2 pair was proven at crop length.

S3 harvest exact-equality after JSON (`thermal_time_deg_h`, `permanent_leaf_damage_fraction`) remains **must-fix-before-tomato** if harvest is asserted after deserialize. D7 save/load reconstructs plants and the rig, continues six hours, and compares structural kg at `1e-9`. It does not harvest after JSON. That does not create a 30-day mass leak.

Provenance already said conservation at `1e-9` is not the tomato blocker. This review agrees.

---

## Documented rate

**Agreement with the sourced NASA BPC band: no.**

The 30-day structural productivity violates that band by more than this review will call agreement. Fresh mass is not the comparison. Structural mass is CH2O-equivalent. The provenance figure is the one checked; it is not massaged.

Sourced band, from `research/00-notes/phase-a-lettuce-physiology.md` PDF-vs-extract table (Wheeler 2020 NASA/TM-20205008832 wins over the working extract):

> Lettuce productivity | 6–8 g m⁻² d⁻¹ | p. 9 and Table 2: **6.2** typical, range 6–8 | context only

This review uses that same band. The physiology note does not give a different one. The hydroponics extract names the same 6–8 as **dry-mass** productivity. MEC BCF 0.40 is why CH2O-equivalent is compared to reported dry mass (physiology, RUE conversion). That conversion is already in the comparison; it is not a reason to move 2.35 into 6–8.

Production bench (provenance P2, same protocol as `test_thirty_day_crop_stays_closed` and D7 `test_known_yield_limit_silent_rue_cannot_open_tomato`):

| Quantity | Value |
| --- | --- |
| Footprint | `lettuce.json` `parameters.footprint_m2.value` = **0.052083 m²** (NASA-design-value; Wheeler 2020, 19.2 plants m⁻²) |
| Area | 3 × 0.052083 = **0.156249 m²** |
| Days | 30 |
| Structural mass | **0.011001 kg** (11.001 g) across three plants |
| Structural rate | 11.000521248121265 g / 0.156249 m² / 30 d = **2.35 g m⁻² d⁻¹** (2.347 before rounding) |
| BPC typical | **6.2 g m⁻² d⁻¹** dry |
| BPC band | **6–8 g m⁻² d⁻¹** dry |
| Factor vs 6.2 | 2.35 / 6.2 = 0.379; under-yields by **2.6×** |
| Fresh (structure + tissue water) | 61.0 g m⁻² d⁻¹ — **not the comparison** |

2.35 is below the band floor of 6 by the same factor of about 2.6. Adding elemental minerals to structure still leaves 2.70 g m⁻² d⁻¹, still outside the band (provenance). D7 measured the same 2.35 g m⁻² day⁻¹ and only asserts the rate is in `(1.0, 6.0)` so a silent RUE bump into the BPC band fails rather than opening tomato. That assertion passing is a tamper guard, not evidence the crop matches BPC.

The skipped tomato test is not a pass.

The bench is already generous versus BPC lighting: 24 h at 300 µmol m⁻² s⁻¹ (25.92 mol m⁻² d⁻¹) rather than BPC 16/8 (17.3 mol m⁻² d⁻¹). Cabin CO2 starts near 2430 ppm, above `co2_ref_ppm` 1100. Temperature 23 °C is on the 20–24 °C plateau. Tank N was not exhausted. The gap is the assembled hourly model, not a dark or starved protocol.

This review will not call a 2.6× miss “agreement.” It will not recommend opening tomato. It will not recommend editing `rue_kg_structural_per_mol_par` in place (D-014).

---

## Phase A gate

Two gates. They are not one word.

**Coordination gate** (`docs/TASKS.md` Wave 2): *D7 green and S4 has no conservation contradiction.*

- D7: this review ran `py -3 -m unittest discover -s sim/tests -t sim -p test_acceptance.py -v` from the repo root and got `Ran 12 tests in 0.920s` then `OK (skipped=1)`. That is green for the lettuce rows. The tomato row is skipped, not passed.
- Conservation contradiction: no, above.

**Coordination gate: met.**

**Brief Phase A gate** (`MARTIAN_AGRICULTURE_GAME_AGENT_BRIEF.md` §15): *Reproduce a documented lettuce experiment headlessly; no resource-accounting contradictions.*

- Headless lettuce NFT, save/load, and §14.3 lettuce rows exist (D6, D7). No Godot viewport.
- Resource-accounting half: met (same conservation judgment).
- Documented-rate half: **not met.** The sourced experiment’s dry productivity is 6–8 g m⁻² d⁻¹, typical 6.2. The model’s structural rate is 2.35 g m⁻² d⁻¹. That is not a reproduction of the documented yield.

**Brief Phase A gate: open.**

Meeting the coordination gate while missing the documented-rate half of the brief gate is the outcome of this review. Do not treat the coordination pass as Phase A closed in the brief’s sense.

**Tomato remains closed** under D-014. Wave 3, dwarf tomato science, a DWC rig, and the six-plant scene stay unscheduled. A walkable room and extra beds stay in Phase C, after the six-plant prototype, which itself waits on tomato. What would withdraw D-014 is a sourced change that puts the structural rate inside 6–8, or a sourced revision of the comparison that the rate then meets, with pH still labeled honestly. Editing RUE in place does not withdraw it.

---

## Next lettuce-only question

Do not start tomato, beds, or walking. Do not change a coefficient.

Write a comparison note, not a retune. The provenance note already names the question this review wants answered next:

Is the BPC comparison unfair because this model starts from a 1 mg seedling (`initial_structural_kg` = 1e-6, class `extension-practice`) occupying the full 0.052083 m² BPC cell from emergence, while the chamber crop was thinned or transplanted larger — or do growth respiration (0.25), maintenance (0.001 kg kg⁻¹ h⁻¹), and incomplete cover on intercepted-PAR RUE already explain the factor of about 2.6?

Physiology already records that Wheeler’s 0.46 g mol⁻¹ RUE is planted-area, sowing-to-harvest, no nursery, and that the 0.80 g mol⁻¹ nursery-then-transplant figure is not used. The note should use those lines, plus Wheeler p. 11 on incomplete cover, rather than inventing a new target or editing JSON.

A later science agent may create only:

- `research/00-notes/phase-a-lettuce-bpc-comparison.md`
- `docs/handoffs/<that-agent-id>-bpc-comparison.md`

That agent must not edit `sim/data/cultivars/lettuce.json`, `sim/data/solutions/half_hoagland.json`, Python, tests, the brief, `research/CATALOG.md`, `research/README.md`, or D-014. It must not recommend opening tomato. This S4 ticket does not write that note.
