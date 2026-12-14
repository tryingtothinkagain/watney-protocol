# Stage 1 Overhaul Proposal — Wave 1–3 Storyboard, Hab 1 Full-Foundation Absorption & Recast Hab 3 Roster (A–D + Wave 3 Bookmark E)

> **Status:** **Proposal ONLY — Awaiting Director Approval** (`docs/AGENT_GUIDE.md`, `D-006`, `D-023`)  
> **Scope:** Zero edits to `CREW_AND_OUTPOST_BIBLE.md`, `HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md`, `MANIFEST.csv`, or game scripts until Samuel approves.  
> **Grounded Against:** `CREW_AND_OUTPOST_BIBLE.md` (v0.6), `HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md` (Rev 2.1), `docs/science/UTILITY_LAYOUT_SANITY_PASS_PROPOSAL.md`, and `docs/MANIFEST.csv`.

---

## 1. The "Who Comes When" Storyboard Arc (`Ship 1` → `Ship 5`)

Under `D-023`, **Meridian Site Services** is a hyper-competent, break-even commercial infrastructure operator — not a sloppy startup improvising with paying tenants' lives. No university (`TIST`), biotech lab, space-insurer, or resource prospector wires **`$50M–$150M`** for a **Ship 4** berth unless Meridian has **already commissioned, staffed, and stress-tested a self-sufficient landlord operation**.

| Wave / Ship | Arrival (UTC) | Who Lands & Why | Commercial & Operational State of Arcadia Planitia |
|---|---|---|---|
| **Precursor Robotic** *(Ships 1 & 2)* | `2031-10-22` & `2033-10-24` | **0 Crew (Autonomous)** | Builds `36 m` ICON Project Olympus pad; deploys **`3 × 40 kWe` FSP** (`120 kWe` N+1) + **`320 m²` ROSA**; relocates **Pad-Side Sabatier ISRU (`+100, +310`)** w/ Micro-Rodwell & `26 m²` radiator to produce **`~28 t` LOX/CH₄** return cache; installs **`109 m²` Block 1 external radiators**, Perchlorate Brine Evaporator & prints `H1–H3` shells/airlocks. |
| **Wave 1: Meridian Foundation** *(Ship 3 · **Hab 1**)* | `2036-01-09` *(Sol -708)* | **4 Meridian Site Staff** *(Nadya, Mateo, Cal, Dr. Samira)* | **26-month proving run BEFORE selling commercial seats:** Commissions H1's central `2,000 L` potable cisterns, UPA/BPA urine distiller, OGA electrolyzer, `500 V DC` HVDC microgrid, NOC/SOC SCADA metering, `H1-GYM-01`, Trauma Medbay, and H2/H3 life-support loops (incl. H2's `120 L/sol` CHX dehumidifier). Proves the outpost is safe, metered, and commercially leasable. |
| **Wave 2: First Commercial Tenants** *(Ship 4 · **Hab 2 & Hab 3**)* | **`2037-12-17`** *(Sol 1 — Alpha Start)* | **8 Paying Specialists** *(Player + 3 in H2; **Options A–D** in H3)* | Meridian opens **Block 1** for commercial leases while Hab 1's 4 builders immediately begin the **680-sol Block 2 (`H4–H6`) build** across the `18.8 m` North Street. Every Wave 2 tenant is backed by a distinct paying sponsor (TIST, biotech, geochem, prospecting, aerospace insurers, DLR/cryosphere, ceramics/glass, spacesuit/robotics OEM) — zero wasted berths, zero landlord dependency on tenants to keep the lights on! |
| **Wave 3: Town Expansion & Media Shock** *(Ship 5 · **Block 2 H4–H6**)* | `2040-05-22` *(Sol 864 — Alpha Finale)* | **12 New Arrivals** *(Meridian dedicated Ops hires + Wave 3 settlers + **Option E: Documentary Producer**)* | `FSP-4/5` (`200 kWe`) + Block 2 personal interiors arrive. Dedicated full-time Station Manager, Propellant Plant Engineer, and Sysadmin relieve H1's lean dual-hatters — and **Option E** lands fresh from Earth with an 8K cinema rig, crashing straight into a weathered 12-person crew that hasn't seen rain or trees in two and a half years! |

---

## 2. How Hab 1 (4 Berths) Cleanly Absorbs the 3 Core Operator Roles

No comic-book polymaths — each Wave 1 Meridian pioneer holds a **realistic industrial dual-hat** directly tied to **Hab 1's already-designed Rev 2.1 rooms** (`B-01 Shop`, `B-02 Utilities Lab`, `B-03+B-04 NOC/SOC`, `MED M-01`, `NE Gym`), while **Meridian Earth HQ** handles back-office accounting, BizDev (`Section 9, Scene 1`!), and vetted software patches over the optical lasercomm link until Wave 3 brings dedicated full-time ops staff to Block 2:

| Core Operator Hole Absorbed | Hab 1 Owner | Why This Dual-Hat Is 100% Real-World Credible | Matching H1 Room & Automated Backup |
|---|---|---|---|
| **1. Site Ops, Logistics, Billing & Commercial Station Management** | **Nadya Koroleva** *(Lead Civil/Structural Engineer & Acting Station Superintendent)* | Just like an Arctic pipeline camp or offshore platform, the **Site Superintendent** signs tenant lease handoffs, commissary stock releases, and Ship 5 cargo manifests on-site while **Meridian Earth HQ's BizDev & Accounting Office** runs the heavy spreadsheets via DTN. Nadya despises Earth paperwork — making her bluntness over utility bills and lease rules completely authentic. | `B-01` Fab Shop + `NOC Rig 2` + East Dining Shift-Briefing Table. |
| **2. Sabatier ISRU Chemical & `28 t` Cryo Propellant Ops** | **Mateo Delgado** *(ECLSS, Central Water & Cryo-ISRU Process Lead)* | **Direct chemical-process overlap:** Ex-offshore desalination & industrial secondary-loop process tech. The Pad-Side Sabatier/SOEC plant (`+100, +310`), Micro-Rodwell (`45 L/sol`), `26 m²` process radiator, and `3.6 kWe` ZBO cryocoolers run **95% autonomously** via SCADA — Mateo monitors pressures/temperatures from `B-02` & `NOC`, runs weekly `Utility_Cart` COPV `N₂/Ar` buffer swaps, and maintains H1's central UPA/RO/OGA/perchlorate-brine core. | `B-02` Outpost Utilities Lab (West Wall: RO, UPA/BPA, OGA, `2,000 L` cisterns) + Exterior Brine Skid `(-45.5, +4.0)`. |
| **3. Outpost Systems, Comms, SCADA & Metering Backbone** | **Callum "Cal" MacLeod** *(Power Microgrid, Heavy Teleops & Industrial SCADA/Comms Lead)* | **Direct offshore/subsea controls overlap:** Modern nuclear/subsea electricians are hands-on **PLC, HVDC switchgear, fiber-optic & RF telemetry engineers**. Cal commissioned H3's Optical Lasercomm (`+49, +16`), Ka-Band Dish (`+58, +8`), and the ruggedized **SCADA/DTN utility-metering rack** inside H1's NOC/SOC (`B-03+B-04`) — backed by **Meridian Earth NOC** for deep software patches and **Wave 2's Option D (Ollie)** for routine electronics/actuator upkeep on Sol 1! | `B-02` Utilities Lab (East Wall: `500 V DC` arc-sealed breakers) + `B-03+B-04` **NOC / SOC Command Bay** (`Rig 1` + SCADA Wall). |
| ***(Bonus Foundation Lock)*** **Safety, Hazmat & Tenant Medical Compliance** | **Dr. Samira Al-Mansoor** *(Flight Surgeon, ER Trauma & Site Safety Officer)* | Signs off perchlorate hazmat brine handling, cabin air/water potability, radiation dosimetry, and mandatory `0.38 g` countermeasure compliance (`H1-GYM-01`) — required by commercial underwriters before Meridian can legally house paying Wave 2 tenants. | `MED M-01` Positive-Pressure Glass Trauma Bay + `H1-GYM-01`. |

> **Honest Scope Note:** Running a 12-person base + building Block 2 on 4 Meridian staff is *deliberately stretched tight* (authentic frontier labor economics!). That's **why** Meridian eagerly hires **Wave 2 tenants** for spot services (e.g., Ollie fixing a sticky actuator, Lukas warning of an SPE storm, Tessa running a water assay) and **why** Wave 3 (`Ship 5`) brings dedicated full-time Propellant, Station-Ops, and Network staff into Block 2!

---

## 3. Complete 12-Crew Block 1 Roster Proposal (`H1` + `H2` + `H3` — Fitting ALL FOUR of A–D!)

Every single Wave 2 berth (`H2` + `H3`) belongs to a **real paying commercial/research sponsor** with **zero redundant specialties**, cleanly mapping onto the 4 basement bays (`B-01..B-04`) of each hab:

| Hab | Wave / Sponsor | Role / Specialty | Working Name | Age / Nat. | Basement Bay | Core Hook to Player |
|---|---|---|---|---|---|---|
| **H1** | Wave 1 · **Meridian** | Lead Structural Builder & Acting Station Manager | **Nadya Koroleva** | 44, F (Russian) | `H1 B-01` Fab/Nozzle Shop + `NOC Rig 2` | Leases, shop brackets, basalt kiln, Block 2 gantry/crane |
| **H1** | Wave 1 · **Meridian** | Flight Surgeon, ER Physician & Safety Compliance | **Dr. Samira Al-Mansoor** | 41, F (American) | `H1 MED M-01` + `H1-GYM-01` | Crew stipends, nutrition, biosecurity & CO₂ health |
| **H1** | Wave 1 · **Meridian** | Central Water/ECLSS & Sabatier Cryo-ISRU Lead | **Mateo Delgado** | 36, M (American) | `H1 B-02` Utilities (Water/UPA/OGA) | Amortized `$/kg O₂` & `$/L` billing, H2 CHX loop, CO₂ bounty |
| **H1** | Wave 1 · **Meridian** | Power Microgrid, Heavy Teleops & SCADA/Comms | **Callum "Cal" MacLeod** | 39, M (Scottish) | `H1 B-02` (`500 V DC`) + `NOC Rig 1` | Amortized `$/kWh` billing, off-peak power, helmet-off risk ethos |
| **H2** | Wave 2 · **TIST** | **Controlled-Environment Agronomist (PLAYER)** | *(Player)* | — | `H2 B-04` Agronomy Lab *(by stair)* | Undercutting Earth food prices, ISRU media, Ship 5 displacement |
| **H2** | Wave 2 · **Pioneer Mars Bio** | Bioregenerative Ecology & Microbial Bio-ECLSS | **Dr. Keiko Takahashi** | 43, F (Japanese) | `H2 B-01` SynBio/DMM Lab | Compost nutrient recovery, mold watchdog, future living soil |
| **H2** | Wave 2 · **Nordic Geochem** | Analytical Geochemist (Water & Regolith Assay) | **Dr. Tessa Lindholm** | 34, F (Swedish) | `H2 B-02` Assay Lab *(Berth 1 rig!)* | ICP reservoir diagnostics, local `CaSO₄`/`MgSO₄` evaporites |
| **H2** | Wave 2 · **Tharsis Resources** | Planetary Field Geologist & Igneous Petrologist | **Dr. Kwame Mensah** | 34, M (British) | `H2 B-03` Petrology/Core Lab | Field prospecting raw basalt & carbonate/gypsum outcrops |
| **H3** | Wave 2 · **Aegis Space Risk** | **Option A:** Aerospace Human Factors & Behavioral Scientist | **Dr. Elena Reyes** | 37, F (American) | `H3 B-01` Human Factors & Psych Lab | Paid fresh-produce cortisol/morale ROI trials (`$`) |
| **H3** | Wave 2 · **Arcadia Cryo / DLR** | **Option B:** Planetary Geophysicist, Glaciologist & Space-Weather Forecaster | **Dr. Lukas Weber** | 39, M (German) | `H3 B-02` Geophysics & Space-Weather Bay | **48-hr SPE Storm Haven warnings** + dust-storm `τ` + ice-sheet mapping |
| **H3** | Wave 2 · **Vesta Ceramic ISRU** | **Option C:** Materials Scientist (Basalt Ceramics, Mineral Wool & Glass) | **Lin Mei-Hua ("Mei")** | 33, F (American) | `H3 B-03` High-Temp Ceramics & Glass Lab | **Spins Kwame's raw basalt into Martian rockwool** + Era 2 glass glazing! |
| **H3** | Wave 2 · **Axiom/xEMU Field OEM** | **Option D:** EVA Suits, Robotics & Precision Controls Technician | **Owen "Ollie" Halvorsen** | 38, M (Canadian) | `H3 B-04` Suits, Robotics & Controls Bench | Keeps 16 xEMU suits/rovers alive + **upgrades your 4-head doser to phase-aware A/B logic!** |

### Zero-Overlap Synergy Check (Why All 4 of A–D Fit Like Clockwork!)
- **The In-Situ Martian Rockwool Dream Team (Zero Redundancy!):**
  - **Kwame (`H2 B-03`, Field Petrologist)** scouts and cores the right plagioclase-basalt + carbonate flux outcrops on surface traverses.
  - **Mei (`H3 B-03`, Basalt Materials/Ceramics Scientist)** actually **melts, dials viscosity, and spins it into hydrophilic Martian basalt wool** (plus sintered scoria LECA & future Era 2 greenhouse glazing!).
  - **Tessa (`H2 B-02`, Analytical Chemist)** assays the leachate for alkaline pH spikes and trace perchlorates.
  - **Player (`H2 B-04`, Agronomist)** acid-conditions and grows real crops in it — breaking Earth rockwool's `$40/plug` cost!
- **Geology vs. Geophysics Split (Zero Redundancy!):**
  - **Kwame** = *surface rock petrology & mineral prospecting* (hand samples, XRF/XRD, outcrops).
  - **Lukas** = *subsurface glaciology & atmospheric/solar physics* (GPR buried ice-aquifer radar, Met Mast dust `τ`, orbital magnetographs, and your **48-hour SPE Solar Storm Automation Gauntlet** trigger!).

> **Alternative Option to Weigh (If You Want a Dedicated IT/Compute Seat Retained):**  
> If you still want a dedicated software/DTN architect (like **Priya Subramanian**) inside H3 instead of Cal + Meridian Earth NOC running SCADA/Comms, the cleanest swap would be merging **Option B (Glaciology)** into **Kwame** (`Field Geologist & Glaciologist`) so `H3 B-02` becomes Priya's Compute/DTN Vault. **Recommendation:** Keep **all four of A–D** as tabled above — Cal's NOC/SOC + Ollie's embedded controls + Meridian Earth NOC already make the outpost's IT/SCADA stack 100% authentic *while* giving Hab 3 four wildly distinct, high-value commercial tenants!

---

## 4. Hab 3 Character Sketches (Options A–D — Ready for Director Reaction)

### Option A (`H3 B-01`) — Dr. Elena Reyes *(37, F, American)*
- **Role & Sponsor:** Aerospace Human Factors & Behavioral Scientist · **Aegis Space Risk & Human-Factors Consortium** (commercial spaceflight insurers & NASA CHAPEA follow-on partners who need hard human-reliability data before underwriting 50-person Wave 3/4 crews).
- **Personality:** Warm, razor-observant, dryly funny, hates clinical jargon — tracks sleep architecture, cortisol swabs, and cognitive reaction drift without making anyone feel like a lab rat. Hosts fiercely competitive H3 tabletop game nights ("unstructured social cohesion telemetry").
- **H3 Basement Bay (`B-01`):** Cognitive testing terminal, salivary-cortisol/actigraphy bench, circadian light-spectrum rig, ergonomic suit-fatigue instrumentation.
- **Gameplay Hook:** Pays you real **`$` research stipends** for controlled **Fresh-Produce & Biophilia ROI Trials** (measuring how your crisp greens, ripe tomatoes, and letting crew visit your green-lit basement measurably cut menu fatigue & human error!). Her published whitepapers back up your commercial pitch to Meridian & Ship 5 insurers.

### Option B (`H3 B-02`) — Dr. Lukas Weber *(39, M, German)*
- **Role & Sponsor:** Planetary Geophysicist, Subsurface Glaciologist & Space-Weather Forecaster · **Arcadia Cryosphere & Orbital Weather Partners** (commercial water-rights surveyors + DLR/ESA radar-glaciology consortium).
- **Personality:** Calm, meticulous, dry German deadpan, thrives in dusty solitude out at the `6 m` Met Mast (`+56, -12`). Treats an accurate 48-hour dust-storm or solar-flare call like a sacred craft; fiercely protective of Arcadia's buried glacier against sloppy over-drilling.
- **H3 Basement Bay (`B-02`):** Ground-penetrating radar (GPR) subsurface aquifer displays, seismic geophone logger, live solar-magnetograph & radiation-flux forecasting wall.
- **Gameplay Hook:** **Owns the 48-hour Solar Particle Event (SPE) Storm Haven warning** (triggering your Act II Full-Automation Gauntlet!) and **regional dust-storm `τ` forecasts** (giving you lead time to negotiate off-peak LED schedules with Cal before ROSA solar output drops). Also a loyal buyer of hot roasted Norland potatoes after freezing exterior Met Mast runs.

### Option C (`H3 B-03`) — Lin Mei-Hua ("Mei") *(33, F, American)*
- **Role & Sponsor:** Materials Scientist — Basalt Ceramics, Spun Mineral Wool & Sintered Glass · **Vesta Ceramic ISRU Inc.** (commercial space-materials startup proving Martian basalt fiberglass, sintered construction bricks, and Era 2 structural glass/glazing).
- **Personality:** Crisp, fiercely competitive at board games, part hard-nosed furnace engineer, part artist (still shoots blue-tinted Martian twilight astrophotography with jury-rigged optics). Obsessed with melt rheology and zero-defect glass annealing.
- **H3 Basement Bay (`B-03`):** High-temp benchtop basalt-melting & fiber-spinning crucible, tensile/porosity tester, microwave sintering test kiln, sintered-glass coupon rack.
- **Gameplay Hook:** **Co-leads your In-Situ Martian Rockwool & Sintered Scoria R&D Arc** alongside Kwame (field rock) and Tessa (leachate assay) — turning high-iron Martian basalt from brittle glassy "shot" into soft hydrophilic mineral wool that slashes your substrate cost by ~90%, plus prototyping **chopped basalt-fiber rebar** for Nadya's `H5`/`H6` walls and **Era 2 skylight greenhouse glass**!

### Option D (`H3 B-04`) — Owen "Ollie" Halvorsen *(38, M, Canadian)*
- **Role & Sponsor:** EVA Suits, Robotics & Precision Mechanical/Controls Technician · **Orbital Field Services / xEMU Suit OEM** (contracted on-site field engineer keeping `$50M+` of 16 xEMU spacesuits, dust seals, `SEV-1` actuators, autonomous bots, and embedded hab controllers alive!).
- **Personality:** Quiet, dry graybeard-at-heart perpetually holding a torque driver or soldering iron, wears faded tech-conference tees under his hab vest, curates the outpost's prized local film/music archive. Zero tolerance for undocumented hacks; instant respect for anyone who actually reads a datasheet.
- **H3 Basement Bay (`B-04`):** Precision xEMU suit-bearing & dust-seal clean bench, rover actuator test rig, hot-air SMD rework station, oscilloscopes, logic analyzers & firmware flashers.
- **Gameplay Hook:** **Your Act II Controller Logic partner!** Upgrades your 4-head peristaltic doser from static rules to **phase-aware Part A vs. Part B nutrient logic** (critical for fruiting tomatoes & potatoes!) and hardens your probe-drift failsafes for the SPE Solar Storm Gauntlet. Also a steady price-sensitive customer for fresh cherry tomatoes at his rework bench.

> **Ship 4 Manifest Fit Check (Audit Only — Zero Edits Yet):** Existing Ship 4 H3 bay allocation (`H3-CMP-01`, `H3-ROB-01`, `H3-SMD-01`, `H3-OPT-01`) totals **`5,600 kg`**. Re-allocating those 4 bays to `H3-HFS-01` (Human Factors `~950 kg`), `H3-GEO-01` (Geophysics/GPR/Met `~1,150 kg`), `H3-MAT-01` (Basalt Ceramics/Spinning Crucible `~1,850 kg`), and `H3-EVA-01` (Suits/Robotics/SMD Bench `~1,550 kg`) totals **`~5,500 kg`** — **net `-100 kg` lighter**, while Meridian's compact SCADA/DTN server cluster moves onto **Ship 3** inside H1's NOC/SOC (`+1,400 kg`, keeping Ship 3 at `~83.2 t ≤ 100 t`)!

---

## 5. Wave 3 (`Ship 5`, Sol 864) Bookmark — *"The Trees & The Lens"*

### Bookmarked Character: **Jules Bennett** *(31, F, American — Option E)*
- **Role & Sponsor:** Commercial Documentary Producer, Outpost Archivist & Investor Liaison · Co-funded by **Meridian's Series-D/IPO Syndicate** & a major Earth documentary network (part public-relations engine for selling Wave 4/5 commercial tickets, part genuine historical record of humanity's first self-sustaining town on Mars).
- **Personality:** Sharp, genuinely passionate, relentlessly energetic, zero malice — she just hasn't lived on Mars for 864 sols yet. Still smells faintly of Earth laundry detergent, talks at Earth-coffee speed, and sees cinematic wonder in things Block 1's veterans stopped noticing a year ago.
- **The Signature Tonal Contrast Beat (*Block 2 Opening / Sol 864+*):**
  - After two and a half years together, all 12 Block 1 pioneers have fallen into a quiet, telegraphic Martian rhythm: scuffed cuffs, automatic glances at pressure gauges before touching a hatch, hands catching dropped tools effortlessly in `0.38 g`, and an unspoken truce forged over power bills, basalt wool, and H2's galley salads.
  - Then **Ship 5** lands on Olympus Pad, **Block 2 (`H4–H6`)** opens its doors to 12 fresh Earth arrivals, and **Jules** marches straight through `Tunnel_H1_H2` into your cramped, green-lit basement lab with a stabilized 8K cinema rig and a wireless boom mic pointed right at your face:
    > *"Wait — don't move! Hold that butterhead right under the grow strip! Earth is losing its mind over the 27-year ROI story — give me ten seconds on what it feels like to break Earth's grocery monopoly! Also, wait — is that actual fresh basil? God, I haven't smelled real green since Houston—"*
  - Behind her, **Cal** is silently muttering the amortized `$/kg` cost of shipping her cinema batteries, **Nadya** is squinting at her un-tethered lens cap, and the Player — standing in dusty coveralls with a pH calibration bottle in one hand — suddenly realizes **they don't feel like a visitor from Texas anymore. They're a Martian.**

---

## 6. Three Quick Decisions for Director Samuel

1. **Approve the Full 12-Crew Block 1 Roster (`H1` Foundation + `H2` Bio/Chem/Geo + `H3` All Four A–D)?** Or would you prefer swapping one H3 slot (e.g., folding Option B Glaciology into Kwame) to keep a dedicated IT/DTN specialist like Priya in H3?
2. **Hab 3 Names & Cast:** Happy with **Dr. Elena Reyes** (A), **Dr. Lukas Weber** (B), **Lin Mei-Hua "Mei"** recast to Basalt Ceramics/Rockwool (C), and **Owen "Ollie" Halvorsen** expanded to EVA Suits/Robotics/Controls (D)? Any names or nationalities you want tweaked?
3. **Wave 3 Bookmark (`Jules Bennett`):** Nail the *"BAM! camera in your face from someone who still remembers what trees look like"* vibe — ready to lock into `CREW_AND_OUTPOST_BIBLE.md` (v0.7) once approved?
