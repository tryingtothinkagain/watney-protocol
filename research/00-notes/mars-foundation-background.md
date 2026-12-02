# Mars foundation background (regolith, geology, architecture)

Systems-engineering context for later agriculture. Hydroponics-first (brief: CORE). Regolith farming is a later, optional, and possibly inferior branch.

Sources are files in `research/04-*` and `research/05-*` plus architecture in `research/03-*`.

---

## 1. Why this matters to a farm

A Martian farm is constrained by **imported mass**, **power**, **water**, and **what the ground actually is**. NASA mission studies (SP-6107, DRA 5.0, 2024 Moon-to-Mars ADD) treat surface stay as conjunction-class: hundreds of days between Earth windows. Jones 2019 uses **450 d** as a nominal recycling-life-support operating time for transit-side math; DRA surface stays are **~400–550 d**. You cannot FedEx a new pump next week.

Power (NASA 2024 surface-power decision in this library) sets how many m² of LED canopy you can light. Wheeler 2020: ~50 m² of crops per person for 2500 kcal at ~40 mol m⁻² d⁻¹ PAR.

---

## 2. Surface materials you might try to use

### 2.1 Global mineralogy (Ehlmann & Edwards 2014)

Orbital spectroscopy: primary basaltic crust (olivine, pyroxene, plagioclase) plus alteration — **phyllosilicates** (Noachian aqueous), **sulfates**, localized **carbonates**, hydrated silica. Dust is globally mixed and iron-oxide rich. Site choice changes:

- water in hydrated minerals vs ice
- dust load on greenhouses
- later ISRU feedstock
- whether “soil” is a clay, a sulfate duricrust, or a basaltic sand

USGS SIM 3292 (Tanaka 2014) is the global geologic map: Amazonian, Hesperian, Noachian units, polar layered deposits, volcanic provinces. Use it for **where** a settlement is, not as a soil recipe.

### 2.2 Shallow ice (Piqueux 2019, 9th Mars abstract)

Widespread mid-latitude shallow water ice. This is the plausible **local water mine** for a farm (BVAD: water from ~1.3 wt% soils, ~8 wt% hydrated minerals, and subsurface ice). The GRL full paper is WANTED; the abstract is on disk.

### 2.3 Atmosphere (BVAD 2022)

Mars atmosphere **95.32 vol% CO₂**. Plants in a habitat still need a controlled cabin mix; the CO₂ resource is outside. BVAD Table 4-85: Mars O₂-only ISRU ~22.7 mT y⁻¹, hardware mass 0.93 mT, ~32 kW (order-of-magnitude, architecture-level).

---

## 3. Simulants (what Earth labs actually grow in)

There is no shipped “Mars soil.” Labs use simulants. They are **not** interchangeable.

| Simulant | Analog of | Notes | File |
| --- | --- | --- | --- |
| **MGS-1** | Curiosity **Rocknest** (global basaltic soil) | Mineral mix. Density 1.29 g cm⁻³. Mean 90 µm, median 60 µm. See oxide/mineral tables in fact sheet. Default general-purpose **physical** analog. | Cannon 2019; Exolith 2021 |
| **JSC Mars-1** | Palagonitic tephra (Hawaii) | Legacy; spectral/engineering, weaker mineral match | Allen 1998 LPSC |
| **MMS** | Saddleback Basalt, Mojave | Mechanical/ISRU tests | Peters 2008 LPSC |
| **DMM (Pioneer Labs)** | Phoenix WCL **soluble leachate** (40 g/L = 1×) | Chemically defined aqueous media for biology. Includes nitrate, phosphate, perchlorate, sulfate, and trace metals. Not a dirt. Preprint 2026. | Greene & Nattermann 2026 |

MGS-1 mineralogy (wt%, as mixed): anorthosite 27.1, glass-rich basalt 22.9, pyroxene 20.3, olivine 13.7, Mg-sulfate 4.0, ferrihydrite 3.5, hydrated silica 3.0, magnetite 1.9, anhydrite 1.7, Fe-carbonate 1.4, hematite 0.5.

Bulk oxides (wt%): SiO₂ 42.9, TiO₂ 0.6, Al₂O₃ 12.8, FeO 11.2, MnO 0.1, MgO 14.6, CaO 7.4, Na₂O 1.5, K₂O 0.6, P₂O₅ 0.1, LOI 5.3.

**Perchlorate is not in standard MGS-1.** Spiked variants exist (MGS-1C and similar). BVAD Table 4-96 Wamelink plant-growth-in-simulant results: Earth-derived media; organic carbon in some “Mars” simulants is a **terrestrial harvest artifact**. Real Mars has no that kind of organic fertility. Do not let a Wamelink-style yield become a CORE crop model without that caveat.

---

## 4. Perchlorate (Hecht 2009 LPSC 2420; Phoenix WCL)

1 cm³ soil into 25 mL water:

- ClO₄⁻ ~ **2 mM** in the leach (identification unambiguous vs nitrate ISE)
- Cl⁻ < 0.5 mM
- Dissolved cations (factor of ~2): Mg²⁺ 4.4, Ca²⁺ 0.3, Na⁺ 2.3, K⁺ 0.4 mM
- pH **8.3 ± 0.5**
- Excess cations imply additional anions (sulfate likely)

Implications for agriculture:

- Highly soluble; will wash into any wet system.
- Chemically inert oxidizer at ambient T; still a **human toxin** and a plant-stressor at these concentrations.
- Hygroscopic; freezing-point depression (Mg(ClO₄)₂ brines). Relevant to ice stability and to any unheated greenhouse.
- Phoenix saw no lateral heterogeneity in the polygon interiors sampled.

**Hydroponics-first is the chemically conservative architecture:** keep roots in a known ½ Hoagland solution, keep raw regolith out of the nutrient loop until the player builds washing, perchlorate-reduction, and toxicity assays. A “just add water to Mars dirt” branch should be allowed to fail.

---

## 5. Mission architecture (imported-mass problem)

| Document | Role |
| --- | --- |
| Hoffman & Kaplan SP-6107 (1997) | First NASA reference mission: ISRU O₂/CH₄, pre-deploy, greenhouse as a study topic |
| Drake DRA 5.0 SP-2009-566 | Conjunction-class, ~400–550 d surface, cargo pre-deploy, ISRU oxygen |
| NASA ESDMD-001 ADD Rev B (2024) | Live Moon-to-Mars architecture |
| MEPAG 2020 goals | Science priorities (ice, geology, life) that also constrain site choice |
| BVAD 2022 | The mass/power/crew-time **numbers** to hang a farm on |
| Levri 2003 ESM guidelines | How to turn volume, power, cooling, and crew-time into kg-equivalent |
| Ho et al. 2022 *npj Microgravity* | **xESM**: segment-indexed ESM (predeploy / transits / surface) plus a reliability penalty; crop-vs-packaged-food example |

ESM is the right “cost” for early-game imports: a pump is not just its dry mass; it is power, cooling, spares, and crew-hours. Jones 2019/2021: buying reliability with identical spares has exponentially worse mass and still misses common-cause failures. Ho 2022 xESM: when mass flies on different legs, single-location ESM mis-costs a predeployed farm; treat as an exploratory multi-segment cost function, not a replacement for BVAD tables (`00-notes/xesm-ho-2022.md`).

---

## 6. What this phase does *not* yet cover

- Cultivar-level physiology (lettuce, tomato, wheat, potato, soybean) — next library pass
- Radiation, reduced gravity plant response
- Full perchlorate phytotoxicity dose–response
- Dust optical depth on greenhouse insolation
- In-situ fertilizer from atmosphere N₂ (Mars air is only ~1.9% N₂; not a free Haber-Bosch feed at scale)

Keep those as labeled gaps.
