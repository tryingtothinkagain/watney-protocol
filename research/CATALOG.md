# Bibliographic catalog

All files live under `research/`. URLs are the download sources used on 2026-10-30. Failed fetches are in **WANTED** at the bottom.

**Index maintenance:** The game brief (`MARTIAN_AGRICULTURE_GAME_AGENT_BRIEF.md` §19) lists every holding. If you add, remove, or move any document in this folder, update **both** this catalog and that §19 index in the same change.

Evidence grades used below:

- **NASA-report** — NTRS technical publication, TM, TP, SP, or ICES paper
- **peer-reviewed** — journal article
- **agency-map** — USGS / MEPAG survey product
- **extension** — university greenhouse practice; useful, not flight-rated
- **vendor-spec** — manufacturer or simulant-lab fact sheet

---

## 01 — Hydroponics systems engineering

### Wheeler_2020_NASA-TM-20205008832_Vertical_Farming.pdf
- **Citation:** Wheeler, R. M. (2020). *NASA's Contributions to Vertical Farming*. NASA/TM-20205008832.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20205008832/downloads/NASA%20TM-2020-5008832%20NASA%27s%20Contributions%20to%20Vertical%20Farming.pdf
- **Why:** Primary source for Biomass Production Chamber (BPC) NFT hardware and consumables. 20 m², four stacked shelves, 64 trapezoidal plastic trays (0.31 m²), one pump + reservoir per shelf outside the chamber, gravity return. Recirculating modified ½ Hoagland/Arnon, EC 1.2 dS m⁻¹, pH 5.8, 0.4 M HNO₃. LED operating life >50,000 h (text). Water ~2 L m⁻² d⁻¹ lettuce to ~5 L m⁻² d⁻¹ wheat/soybean. Area: ~20–25 m² for one human’s O₂, ~50 m² for 2500 kcal.
- **Use in sim:** Default hydroponic architecture, water/nutrient/acid rates, lighting life, crop area per crew.

### Wheeler_2022_NTRS_Space_Agriculture_Essay.pdf
- **Citation:** Wheeler, R. M. (2022). Space agriculture essay (Rev. 4). NASA NTRS 20220003933.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20220003933/downloads/Space%20Agriculture%20Essay%20Rev%204.pdf
- **Why:** Compact narrative of space crop systems, constraints, and research history.

### Wheeler_2024_Frontiers_Vertical_Farming_Efficiency.pdf
- **Citation:** Wheeler, R. M. (2024). Frontiers in Science paper on vertical farming efficiency.
- **Grade:** peer-reviewed
- **URL:** https://www.frontiersin.org/articles/10.3389/fsci.2024.1465403/pdf
- **Why:** Updates lighting/efficiency arguments after the 2020 TM.

### Wheeler_2014_NASA_CEA_Testing_for_Space_Habitats.pdf
- **Citation:** Wheeler, R. M. (2014). CEA testing for space habitats. NASA.
- **Grade:** NASA-report
- **Why:** Habitat-scale CEA test context (BIO-Plex lineage, chamber testing).

### Wheeler_2017_Plants_for_Space_Travel_UCF.pdf
- **Citation:** Wheeler, R. M. (2017). Plants for space travel. UCF slides.
- **Grade:** NASA-report (presentation)
- **Why:** Survey slides; Open Agriculture 2017 journal version is WANTED (De Gruyter 404).

### Monje_2021_NASA_Space_Crop_Production_Goals.pdf
- **Citation:** Monje, O. (2021). Space crop production: goals and challenges. NASA NTRS 20210023770.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20210023770/downloads/Monje_ASA_SpaceCropProduction_Goals_Challenges.pdf
- **Why:** Current NASA crop-production goals (VEGGIE/APH era), what “success” means for space agriculture.

### Stutte_2003_NASA_Autonomous_Control_Hydroponic_Chamber.pdf
- **Citation:** Stutte, G. W., et al. (2003). Autonomous control of a hydroponic chamber. NASA NTRS 20030062824.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20030062824/downloads/20030062824.pdf
- **Why:** Control loops for pH, EC, and environment — the automation the brief requires instead of manual watering.

### CELSS_1988_NASA_Nutrient_Delivery_Workshop.pdf
- **Citation:** NASA (1988). Nutrient delivery systems workshop. NTRS 19880004472.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/19880004472/downloads/19880004472.pdf
- **Why:** Early CELSS nutrient-delivery options (NFT, porous tubes, aeroponics). Historical design space.

### Volk_Cullingford_1992_Crop_Growth_Lunar_Farm.pdf
- **Citation:** Volk, T., & Cullingford, H. (1992). Crop growth in a lunar farm. NASA NTRS 19930004806.
- **Grade:** NASA-report
- **Why:** Closed-farm mass-flow thinking; lunar analog, transferable closure math.

### Lunn_2024_npjMicrogravity_Nitrogen_Accountancy_Space_Agriculture.pdf
- **Citation:** Lunn, G., et al. (2024). Nitrogen accountancy in space agriculture. *npj Microgravity*.
- **Grade:** peer-reviewed
- **URL:** https://www.nature.com/articles/s41526-024-00428-x.pdf
- **Why:** Nitrogen mass balance — fertilizer import vs recycling from inedible biomass. Ties to BVAD’s 90–100 kg fertilizer salt / CM / year.

### FAO_2013_Greenhouse_Vegetable_Crops_i3284e.pdf
- **Citation:** FAO (2013). *Good Agricultural Practices for greenhouse vegetable crops*.
- **Grade:** extension (UN agency handbook)
- **URL:** https://www.fao.org/3/i3284e/i3284e.pdf
- **Why:** Commercial greenhouse practice at scale: irrigation, climate, disease. Earth baseline, not Mars-rated.

### KState_Marr_Hydroponic_Systems_MF1169.pdf
- **Citation:** Marr, C. W. *Hydroponic Systems*. Kansas State University MF-1169. Marked outdated / historical.
- **Grade:** extension
- **URL:** https://www.ksre.k-state.edu/historicpublications/pubs/MF1169.pdf
- **Why:** NFT vs bag vs rockwool. **Pump-off kills plants quickly.** UV-resistant PE grow bags last ~2 years. NFT channels: PE film liners or PVC pipe; slope ~3 in / 100 ft. Closed systems accumulate Na/B unless dumped. Useful failure-mode language; dollar costs are obsolete.

### UF_IFAS_HS1274_Hydroponic_Water_Nutrient_Management.pdf
- **Citation:** Hochmuth, R. C., et al. (2015, reviewed 2025). Water and nutrient management for greenhouse hydroponic vegetables in Florida. UF/IFAS HS1274.
- **Grade:** extension
- **URL:** https://edis.ifas.ufl.edu/publication/HS1274/pdf
- **Why:** EC 1.5–3.5 dS m⁻¹ typical Florida feed; leachate EC should stay within ~1.0 of feed; 10–20% leach fraction in open media systems. Irrigation timers, sensors, surge protection. Practice, not MTBF.

### Cornell_CEA_Hydroponic_Lettuce_Handbook.pdf
- **Citation:** Cornell CEA. Hydroponic lettuce handbook.
- **Grade:** extension
- **URL:** https://cpb-us-e1.wpmucdn.com/blogs.cornell.edu/dist/8/8824/files/2019/06/Cornell-CEA-Lettuce-Handbook-.pdf
- **Why:** Commercial NFT/DFT lettuce operations, labor, sanitation, setpoint culture. Later crop-physiology phase will use this more.

---

## 02 — Life support, ESM, reliability

### Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf
- **Citation:** Ewert, M. K., et al. (2022). *Baseline Values and Assumptions Document* (BVAD), Rev. 2. NASA/TP-2015-218570-REV2. NTRS 20210024855.
- **Grade:** NASA-report (**primary logistics tables**)
- **URL:** https://ntrs.nasa.gov/api/citations/20210024855/downloads/BVAD_2.15.22-final.pdf
- **Why:** Canonical NASA numbers for plant-growth-chamber ESM, lighting, hydroponic support per gram dry biomass, fertilizer 90–100 kg / CM / year, transpiration, Mars ISRU, HPS lamp life 20–24×10³ h. Table 4-88 PGC ESM is still HPS-era (lamps/ballasts not updated to LEDs). Table 4-96 Wamelink simulants: Earth-derived; organic C is a harvest artifact; perchlorate is **not** in that table — use Hecht.
- **Use in sim:** Default imported-mass, power, logistics, fertilizer, and lamp-replacement rates until LED-updated ESM exists.

### Hanford_2004_NASA-CR-2004-208941_ALS_BVAD.pdf
- **Citation:** Hanford, A. J. (2004). Advanced Life Support BVAD. NASA/CR-2004-208941.
- **Grade:** NASA-report
- **URL:** https://spacearchitect.org/pubs/NASA-CR-2004-208941.pdf
- **Why:** Ancestor of the 2022 BVAD; useful for tracing how numbers moved.

### Levri_2003_NASA-TM-2003-212278_ESM_Guidelines.pdf
- **Citation:** Levri, J. A., et al. (2003). *Advanced Life Support Equivalent System Mass Guidelines*. NASA/TM-2003-212278.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20040021355/downloads/20040021355.pdf
- **Why:** Definition of ESM: mass + (volume, power, cooling, crew-time) converted to equivalent launch mass. This is the right cost function for “imported kg” in the game.

### Ho_2022_npjMicrogravity_Extension_of_ESM_Mars.pdf
- **Citation:** Ho, D., Makrygiorgos, G., Hill, A., & Berliner, A. J. (2022). Towards an extension of equivalent system mass for human exploration missions on Mars. *npj Microgravity*, 8, 30. https://doi.org/10.1038/s41526-022-00214-7 (PMC9345954)
- **Grade:** peer-reviewed
- **URL:** https://www.nature.com/articles/s41526-022-00214-7.pdf
- **Why:** Published **xESM** paper (CUBES). Standard Levri ESM is one location at a time; xESM sums segment-specific equivalency and location factors (predeploy, transits, surface, return) and adds a reliability/uncertainty mass penalty. Illustrative case is crop production vs packaged food. Authors explicitly say the framework is **not complete**.
- **Use in sim:** Multi-segment imported-mass accounting (predeployed greenhouse vs crew-carried); 70-day packaged-food buffer until first harvest; do not treat single-location ESM as total mission cost. Exploratory cost function, not a replacement for BVAD tables. Supplementary figures were 403; numbers in the paper’s figures need the SI before they become sim defaults.

### Jones_2019_ICES_High_Reliability_More_Than_Spares.pdf
- **Citation:** Jones, H. W. (2019). High reliability requires more than providing spares. ICES-2019-14. NTRS 20190027319.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20190027319/downloads/20190027319.pdf
- **Why:** ISS ECLSS flight MTBF often much worse than MADS estimates. OGS pump: 189,433 h estimated vs 35,000 h flight. UPA FCPA: 22,759 h estimated vs **1,000 h** flight. H2 sensor: 57,803 h estimated vs 2,600 h flight. Common-cause failures, infant mortality, unknown unknowns. Spares-only reliability is an **upper bound**.
- **Use in sim:** Do not treat catalog MTBF as destiny. Model surprise failures and design/manufacturing errors.

### Jones_2021_ICES_Redundancy_How_Many_Spares.pdf
- **Citation:** Jones, H. W. (2021). Redundancy: how many spares. ICES. NTRS 20210010767.
- **Grade:** NASA-report
- **Why:** Spares mass grows steeply with target reliability. Poisson cold-spare math.

### Lange_2012_Reliability_Impacts_Life_Support_Architecture.pdf
- **Citation:** Lange, K. E. (2012). Reliability impacts on life support architecture. NTRS 20120006481.
- **Grade:** NASA-report
- **Why:** Architecture (physico-chemical vs bioregenerative) changes the reliability/ESM trade.

### Gondolph_2007_Foods_Mars_ESM_Seed_Processor.pdf
- **Citation:** Gondolph, A., et al. (2007). Foods for Mars / ESM of seed processing. NTRS 20070031842.
- **Grade:** NASA-report
- **Why:** Food-system ESM beyond the growth chamber (processing, not just biomass).

### Zeidler_2020_CEAS_Crop_Cultivation_ESM.pdf
- **Citation:** Zeidler, C., et al. (2020). Crop cultivation ESM. *CEAS Space Journal*.
- **Grade:** peer-reviewed
- **URL:** https://link.springer.com/content/pdf/10.1007/s12567-020-00317-5.pdf
- **Why:** Independent crop-chamber ESM comparison (non-NASA).

---

## 03 — NASA colonization architecture

### Drake_2009_NASA-SP-2009-566_DRA5.pdf
- **Citation:** Drake, B. G. (ed.) (2009). *Human Exploration of Mars Design Reference Architecture 5.0*. NASA/SP-2009-566.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/20090012109/downloads/20090012109.pdf
- **Why:** Canonical conjunction-class surface stay (~400–550 d), ISRU oxygen, pre-deployed cargo. Sets the “how much can you import per window” problem.

### Drake_2008_DRA5_Executive_Summary.pdf
- **Citation:** Drake, B. G. (2008). DRA 5.0 executive summary. NTRS 20090010571.
- **Grade:** NASA-report
- **Why:** Shorter briefing of the same architecture. Large file (scanned).

### Drake_2010_IEEE_DRA5_Summary_Paper.pdf
- **Citation:** Drake, B. G., et al. (2010). DRA 5.0 summary paper. IEEE / NTRS 20090040343.
- **Grade:** NASA-report
- **Why:** Conference-length DRA 5.0.

### Hoffman_Kaplan_1997_NASA-SP-6107_Mars_Reference_Mission.pdf
- **Citation:** Hoffman, S. J., & Kaplan, D. I. (eds.) (1997). *Human Exploration of Mars: The Reference Mission of the NASA Mars Exploration Study Team*. NASA/SP-6107.
- **Grade:** NASA-report
- **URL:** https://ntrs.nasa.gov/api/citations/19980037039/downloads/19980037039_Update.pdf
- **Why:** Ancestor of DRA 5.0. ISRU, surface power, in-situ propellant, greenhouse concepts at mission-architecture level.

### MEPAG_2020_Mars_Science_Goals.pdf
- **Citation:** MEPAG (2020). *Mars Science Goals, Objectives, Investigations, and Priorities*.
- **Grade:** agency-map (community goals)
- **URL:** https://www.lpi.usra.edu/mepag/about/MEPAGGoals_2020_MainText_Final.pdf
- **Why:** What NASA science community thinks must be known (ice, habitability, geology) — site-selection constraints for a farm.

### MEPAG_2020_Goals_Hierarchical_Summary.pdf
- **Citation:** MEPAG (2020). Hierarchical summary of goals.
- **Grade:** agency-map
- **URL:** https://www.lpi.usra.edu/mepag/reports/reports/MEPAGGoals_2020_Summary_Final.pdf

### NASA_ESDMD-001_ADD_RevB_Moon_to_Mars.pdf
- **Citation:** NASA (2024). *Moon to Mars Architecture Definition Document*, ESDMD-001, Rev. B.
- **Grade:** NASA-report
- **Why:** Current (as of collection date) exploration architecture. Replaces older DRA as the live NASA plan. First download URL 404’d; this file is the successful fetch.

### NASA_2024_Moon_to_Mars_Architecture_Executive_Overview.pdf
- **Citation:** NASA (2024). Moon to Mars architecture executive overview.
- **Grade:** NASA-report
- **Why:** Short form of the ADD.

### NASA_2024_Mars_Surface_Power_Technology_Decision.pdf
- **Citation:** NASA (2024). Mars surface power technology decision.
- **Grade:** NASA-report
- **Why:** Power is the binding constraint on lighting and ISRU. Farm area scales with kilowatts.

---

## 04 — Martian regolith, simulants, chemistry

### Cannon_2019_Icarus_MGS-1_Mars_Global_Simulant.pdf
- **Citation:** Cannon, K. M., et al. (2019). Mars Global Simulant MGS-1: A Rocknest-based, high-fidelity mineralogical analog. *Icarus* 317, 470–478.
- **Grade:** peer-reviewed
- **URL:** https://cdn.shopify.com/s/files/1/0398/9268/0862/files/Cannon_MGS-1c.pdf?v=1593618500
- **Why:** Best current **general-purpose** Mars soil analog (Curiosity Rocknest). Mineral-mix, not a dyed Earth soil.

### Cannon_2021_MGS-1_Fact_Sheet.pdf
- **Citation:** Exolith Lab (Nov 2021). MGS-1 fact sheet.
- **Grade:** vendor-spec (lab that makes the simulant; mineralogy matches the paper)
- **Why:** Quick numbers: uncompressed bulk density **1.29 g cm⁻³**, mean particle size 90 µm, median 60 µm, range >0.04–600 µm. Mineralogy wt%: anorthosite 27.1, glass-rich basalt 22.9, pyroxene 20.3, olivine 13.7, Mg-sulfate 4.0, ferrihydrite 3.5, hydrated silica 3.0, magnetite 1.9, anhydrite 1.7, Fe-carbonate 1.4, hematite 0.5. Bulk oxides: SiO₂ 42.9, MgO 14.6, Al₂O₃ 12.8, FeO 11.2, CaO 7.4, Na₂O 1.5, K₂O 0.6, P₂O₅ 0.1, LOI 5.3. **Does not include perchlorate** unless using an MGS-1C / perchlorate-spiked variant.

### Allen_1998_LPSC_JSC_Mars-1_Simulant.pdf
- **Citation:** Allen, C. C., et al. (1998). JSC Mars-1: A Martian soil simulant. LPSC XXIX, 1690.
- **Grade:** NASA-report (abstract)
- **URL:** https://www.lpi.usra.edu/meetings/LPSC98/pdf/1690.pdf
- **Why:** Legacy palagonitic tephra simulant. Still cited; less mineralogically faithful than MGS-1.

### Peters_2008_LPSC_Mojave_Mars_Simulant.pdf
- **Citation:** Peters, G. H., et al. (2008). Mojave Mars Simulant (MMS). LPSC XXXIX, 1779.
- **Grade:** NASA-report (abstract)
- **URL:** https://www.lpi.usra.edu/meetings/lpsc2008/pdf/1779.pdf
- **Why:** Saddleback Basalt crushed simulant used in many engineering tests (rover, ISRU).

### Greene_Nattermann_2026_bioRxiv_Defined_Mars_Media_DMM.pdf
- **Citation:** Greene, H., Nattermann, U., Stork, D. A., Martin, F. R., Schubert, M. G., et al., including Kounaves, S. P., & DeBenedictis, E. A. (2026). Defined Mars Media (DMM), a chemically defined simulant of the soluble macro- and micro-nutrients in Mars regolith for use in biological research. *bioRxiv* doi:10.64898/2026.04.24.719001 (v2, 10 June 2026). **Preprint, not peer-reviewed.**
- **Grade:** preprint (Pioneer Labs; coauthors include Phoenix WCL PI Kounaves; Hecht listed as reviewer on the MEPAG poster)
- **URL:** https://www.biorxiv.org/content/10.64898/2026.04.24.719001v2.full.pdf
- **Why:** This is the biology-first analog. Physical simulants (MGS-1, JSC Mars-1, MMS) match mineralogy and mechanics; they are batch-variable as aqueous leachates and usually omit perchlorate and soluble phosphate. DMM is a **reproducible salt recipe** for the soluble fraction of mixing **40 g regolith / L water (1×)**, matching Phoenix WCL extraction conditions, up to **800 g/L (20×)**. Macronutrients from Phoenix WCL + Curiosity SAM + Phoenix-site mimic leachates; micronutrients from simulant leachates plus solubility modeling. Includes nitrate, phosphate, sulfate, perchlorate (Mg and Ca), and a defined trace-metal mix.
- **Not a potting soil.** It does not simulate texture, dust, or insoluble minerals. Carbon is **added** (acetate as an ISRU-from-atmosphere stand-in). TES buffer is optional lab convenience. Eight bacteria grew with DMM as the sole N/P/S/metal source; *E. coli* and *B. subtilis* did poorly relative to *C. necator* / *P. putida*. Use for microbial ISRU, perchlorate/nitrate toxicity, and later “can you fertilize from dirt leachate” branches. Do not treat growth in DMM as proof that higher plants will thrive in raw regolith.
- **Use in sim:** Soluble-ion recipe for a “regolith tea” / bio-ISRU tank. Sensitivity experiments in the paper are the right way to handle composition uncertainty (order-of-magnitude swings still often permit growth).

### Nattermann_2026_MEPAG_Defined_Mars_Media.pdf
- **Citation:** Nattermann, U., Greene, H., et al. (April 2026). Defined Mars Media (DMM)… MEPAG meeting poster.
- **Grade:** agency-map (conference poster)
- **URL:** https://www.hou.usra.edu/meetings/mepagapril2026/presentations/Wednesday/1704_Nattermann.pdf
- **Why:** Two-page visual of the DMM pipeline (in-situ data + solubility modeling + simulant leaching) and the strain heatmap. Notes commercial 20× DMM via Space Resource Technologies.

### Martin_Schubert_2026_bioRxiv_Bioplastic_from_Mars_Resources.pdf
- **Citation:** Martin, F. R., Schubert, M. G., Greene, H., et al. (2026). Bioplastic production from simulated 100% in situ Mars resources. *bioRxiv* doi:10.64898/2026.09.14.748363. **Preprint.**
- **Grade:** preprint (Pioneer Labs)
- **URL:** https://www.biorxiv.org/content/10.64898/2026.09.14.748363v1.full.pdf
- **Why:** Uses DMM as the nutrient base. Screens 16 organisms; evolves *Cupriavidus necator* (sPL.001) to make PHA from DMM + acetate + water. Agriculture-adjacent: same leachate chemistry, different product (plastic vs food). Flask-scale; not a greenhouse paper.

### Hecht_2009_LPSC_Perchlorate_Martian_Soil.pdf
- **Citation:** Hecht, M. H., et al. (2009). Perchlorate in Martian soil: Evidence and implications. LPSC XL, 2420. (Science 2009 paper is WANTED.)
- **Grade:** NASA-report (conference; Phoenix MECA/WCL)
- **URL:** https://www.lpi.usra.edu/meetings/lpsc2009/pdf/2420.pdf
- **Why:** Phoenix Wet Chemistry Lab: ~**2 mM ClO₄⁻** in 1 cm³ soil / 25 mL water leach; Cl⁻ < 0.5 mM; cations Mg²⁺ 4.4, Ca²⁺ 0.3, Na⁺ 2.3, K⁺ 0.4 mM (factor of ~2); pH **8.3 ± 0.5**. Perchlorate is highly soluble, chemically inert at ambient T, depresses freezing point. Any later “grow in regolith” branch must treat perchlorate as a toxin/oxidizer/hygroscopic salt, not ignore it.
- **Use in sim:** Default toxic-salt constraint on in-situ media. Hydroponics-first architecture exists partly to avoid this.

---

## 05 — Mars geology and surveys

### Tanaka_2014_USGS-SIM-3292_Geologic_Map_Sheet.pdf
- **Citation:** Tanaka, K. L., et al. (2014). Geologic map of Mars. USGS SIM 3292, map sheet.
- **Grade:** agency-map
- **URL:** https://pubs.usgs.gov/sim/3292/pdf/sim3292_map.pdf
- **Why:** Global 1:20,000,000 geologic map. Site context (Amazonian vs Hesperian vs Noachian units, polar ice, volcanic provinces). ~35 MB.

### Tanaka_2014_USGS-SIM-3292_Geologic_Map_of_Mars_Pamphlet.pdf
- **Citation:** Tanaka et al. (2014). SIM 3292 pamphlet.
- **Grade:** agency-map
- **URL:** https://pubs.usgs.gov/sim/3292/pdf/sim3292_pamphlet.pdf
- **Why:** Unit descriptions, methods, age model.

### Tanaka_2014_USGS-SIM-3292_Description_of_Map_Units.pdf
- **Citation:** Tanaka et al. (2014). Description of map units with locality images.
- **Grade:** agency-map
- **URL:** https://pubs.usgs.gov/sim/3292/pdf/sim3292_dmu_with_locality_images.pdf

### Ehlmann_Edwards_2014_Mineralogy_of_the_Martian_Surface.pdf
- **Citation:** Ehlmann, B. L., & Edwards, C. S. (2014). Mineralogy of the Martian surface. *Annual Review of Earth and Planetary Sciences*.
- **Grade:** peer-reviewed
- **URL:** https://web.gps.caltech.edu/classes/ge140a/Stable_Isotope_W19/Problem_Sets_files/Ehlmann%20%26%20Edwards%202014.pdf
- **Why:** Orbital mineralogy (phyllosilicates, sulfates, carbonates, olivine, pyroxene). Tells you which sites have hydrated minerals vs primary basalt — relevant to water, dust, and later ISRU/regolith farming.

### Piqueux_2019_9thMars_Shallow_Water_Ice.pdf
- **Citation:** Piqueux, S., et al. (2019). Widespread shallow water ice on Mars. 9th International Conference on Mars (extended abstract). GRL full paper is WANTED.
- **Grade:** NASA-report (conference)
- **URL:** (9th Mars conference copy on disk)
- **Why:** Mid-latitude shallow ice — the farm’s local water source if ISRU ice mining is allowed. Architecture-level, not a crop paper.

---

## WANTED (failed or paywalled this haul)

| Item | Why wanted | What happened |
| --- | --- | --- |
| Wheeler 2017 *Open Agriculture* “Agriculture for Space” | Peer-reviewed version of the UCF slides | De Gruyter/Sciendo 404 / empty file |
| Massa 2017 *Open Agriculture* VEG-01 ISS | ISS Veggie hardware and crew operations | De Gruyter 404 / empty |
| Hecht et al. 2009 *Science* perchlorate paper | Archival Phoenix WCL paper | Science 403/404; LPSC 2420 is the OA stand-in |
| Piqueux et al. 2019 *GRL* shallow ice | Full paper behind AGU | AGU 403; 9th Mars abstract kept |
| Smith et al. 2001 *Science* MOLA topography | Global topography | Science paywall |
| Bugbee 1989 NASA wheat/CEA | Classic nutrient/energy numbers | NTRS 404 at the URL tried |
| VT SPES-463 NFT systems | Extension NFT hardware detail | pubs.ext.vt.edu timeout |
| NASA ADD first URL | Moon-to-Mars ADD | 404; **Rev B succeeded** as `NASA_ESDMD-001_ADD_RevB_Moon_to_Mars.pdf` |
| Commercial HDPE NFT trough UV-life datasheets | Trough replacement interval | Not acquired; would be vendor-claim anyway |
| Magnetic-drive / diaphragm pump MTBF for nutrient duty | Pump life in acidified, oxygenated, slightly saline NFT | Not in NASA BPC papers as a table; ISS pump ORUs are a poor but documented analog |
| Ho 2022 xESM supplementary inventory tables | Figure percentages (predeploy ~35% xESM drop) | Springer ESM 403; main paper is on disk |

Retry these before inventing numbers. Until then, keep the gap explicit in the model.
