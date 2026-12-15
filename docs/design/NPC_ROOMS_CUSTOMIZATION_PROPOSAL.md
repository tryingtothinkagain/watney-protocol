# NPC Bedroom & Office/Lab Customizations — All 11 Block 1 Crew (`D-030`)

> **Status:** **DIRECTOR APPROVED (`D-030`, 2026-12-15)** — Ready for phased 3D implementation (`docs/AGENT_GUIDE.md`, `D-006`)  
> **Grounded Against:** `CREW_AND_OUTPOST_BIBLE.md` (v0.7 Director Approved), `HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md` (Rev 2.1 + `D-030` NOC↔Shop swap), `HAB_INTERIOR_UTILITIES_AUDIT.md`, `docs/MANIFEST.csv` (`D-030` reconciled mass & trimmed berths/books), and `site_builder.gd` berth/bay geometry.

---

## Design Principles (Starship Realism + Instant Visual Storytelling)

1. **Respect the `~15–25 kg` Personal Kit Cap (`CRW-W1-01` / `CRW-W2-01`) & Trimmed Berth Mass (`D-030`):** Nobody flew a mahogany dresser or a 3-sided wall of bookshelves from Earth. Every crew berth shares the trimmed standard hardware shell (**`290 kg/berth`**, down from `370 kg/berth` — platform bed, nightstand, walnut desk, **1 compact shelf left of desk + compact caddy by the door**, monitor, chair, rug, plus a curated outpost library totaling **`75.4 kg` / `100` vols** across `H1–H3`) and gets its soul from **lighting temperature (`K`)**, **bedding/throw/rug palettes**, **lightweight pinned maps/photos/prints**, **compact personal mementos (`< 5 kg` total)**, and **`0 kg` Earth-mass local Martian craft** (PEEK-printed hooks, salvaged lander-aluminum trays, polished Arcadia basalt cobbles).
2. **Carryable / Relocatable Personal Props (`D-030`):** Key signature personal items (e.g., **Mateo's travel acoustic guitar**, **Kwame's magnetic chess set**, **Samira's stethoscope**, **Mei's telephoto camera**, **Elena's board-game pouches**) are designed as **carryable/relocatable props** that move with their owner between berth, lounge, and workstation rather than staying glued permanently to one spot!
3. **The "1.5-Second Occupancy-Light Read":** The moment you open a berth door or step past a basement bay and the occupancy-aware lights click on, the color palette, lighting warmth, focal prop, and wall pinboard immediately tell you *who lives or works here* — zero exposition needed.
4. **Every Office/Lab Links Visually Back to the Player's Gameplay:** Each basement workspace includes at least one concrete physical prop or whiteboard note connecting straight to your Agronomy Lab (`H2 B-04`), the Martian `$` economy, or the 680-sol Block 2 build (keeping clinical/status boards **neutral placeholders** until live telemetry hooks up!).

---

## Quick-Compare Roster & Room Customization Table (All 11 NPCs + Player Context)

| Hab | Crew Member | Berth *(Loc)* | Bedroom Lighting & Textile Signature | Hero Bedroom Memento | Office / Basement Bay | Hero Lab Focal Prop & Player Link |
|---|---|---|---|---|---|---|
| **H1** | **Nadya Koroleva** *(Rus · Builder/Supt)* | `H1 B1` *(SW)* | `3000 K` warm utilitarian · Charcoal duvet, burnt-rust knit throw | Brass plumb-bob, calipers, Cyrillic notes/book & worn leather gloves | **`H1 B-03+B-04`** Unified Full Machine & Nozzle Shop | **Full-size 5-axis CNC, floor drill press, twin grinders, heavy layout tables**, nozzle jig & custom LED brackets |
| **H1** | **Callum "Cal" MacLeod** *(Scot · Power/SCADA)* | `H1 B2` *(NW)* | `3200 K` crisp amber-neutral · Slate duvet, muted Scottish tartan wool throw | Steel thermos, FSP reactor wiring binders & North Sea rig photo | **`H1 B-01`** Compact NOC/SOC + `B-02` Utilities East | Dual teleop rigs, SCADA racks, arc-sealed `500 V DC` bench & **amortized `$/kWh` board** *(upstairs `H1-TEL-01` removed!)* |
| **H1** | **Mateo Delgado** *(Am · Water/Cryo-ISRU)* | `H1 B3` *(SE)* | `2700 K` warm acoustic · Deep denim duvet, terracotta desert-weave throw | **Carryable travel acoustic guitar** *(manifested `2.2 kg`)* & Corpus Christi bay photo | `H1 B-02` Utilities West (RO/UPA/OGA) | `2,000 L` cisterns, Sabatier cryo gauge board & **H2 CHX condensate return meter** + `$/kg O₂` note |
| **H1** | **Dr. Samira Al-Mansoor** *(Am · ER/Safety)* | `H1 B4` *(NE)* | `4500 K` clean clinical-calm · Crisp white-linen duvet, deep navy throw | Carryable Litmann stethoscope, McMurdo patch & spotless color-coded binders | `H1 MED M-01` Positive-Pressure Glass ER | Articulated trauma bed, ultrasound, `+15 Pa` medical `O₂` & **neutral placeholder clinical/compliance board** |
| **H2** | **Dr. Tessa Lindholm** *(Swe · Analyt. Chem)* | `H2 B1` *(SW · Rig!)* | `4200 K` clean Nordic daylight · Oatmeal linen duvet, pale sage knit throw | Copper-tint gooseneck **pour-over coffee rig**, sourdough jar & Swedish birch print | `H2 B-02` Analytical Geochem Lab | Benchtop ICP-OES/IC, acid fume scrubber, calibration curves & labeled **`H2-RES-B Ca²⁺` sample vials** |
| **H2** | **Dr. Keiko Takahashi** *(Jpn · Bio-ECLSS)* | `H2 B2` *(NW)* | `2800 K` serene warm glow · Indigo sashiko-stitch duvet, moss-green throw | **Japanese calligraphy scroll/art**, sealed micro-moss **terrarium flask** & botanical sketches | `H2 B-01` SynBio & DMM Lab | Glowing anaerobic bioreactors, Class II biosafety hood, `-80 °C` freezer & **Player root-compost bin** |
| **H2** | **Dr. Kwame Mensah** *(Brit · Field Geologist)* | `H2 B3` *(SE)* | `3100 K` warm study · Espresso duvet, ochre/gold geometric-trim runner | **Carryable magnetic travel chess set** & framed Arcadia HiRISE outcrop map | `H2 B-03` Petrology & Core Lab | Wet thin-section rock saw w/ slurry catch, XRF scanner & numbered basalt cores tagged **`FOR MEI / PLAYER WOOL`** |
| **H2** | ***THE PLAYER*** *(TIST Agronomist)* | *`H2 B4` (NE)* | *Customizable baseline (`3500 K`)* | *TIST mug & Dr. Harlan Reeves' laminated pH card* | *`H2 B-04` Agronomy Lab (by stair)* | *NFT racks, DWC buckets, 4-head doser, autoclave & Lab PC (already built!)* |
| **H3** | **Dr. Elena Reyes** *(Am · Human Factors)* | `H3 B1` *(SW)* | `3000 K` warm cozy · Dusty rose-clay duvet, cream waffle-knit throw | Stack of compact **Euro board games** & pinned crew candid polaroids | `H3 B-01` Human Factors & Psych Lab | Circadian spectrum dome, salivary-cortisol tray & **`FRESH GREENS vs. CORTISOL ROI`** whiteboard |
| **H3** | **Dr. Lukas Weber** *(Ger · Geophys/Weather)* | `H3 B2` *(NW)* | `4600 K` crisp cool-neutral · Charcoal duvet, ice-blue technical-fleece throw | Framed **SHARAD Mars radar cross-section** & Alpine mountaineering carabiner | `H3 B-02` Geophysics & Space-Weather Bay | Live **solar-magnetograph & 48-hr SPE Storm Alert wall**, GPR ice maps & dust-tau (`τ`) plotter |
| **H3** | **Lin Mei-Hua ("Mei")** *(Am · Basalt Ceramics)* | `H3 B3` *(SE)* | `3200 K` studio warm · Deep twilight-cobalt duvet, burnt-amber accent pillow | Jury-rigged **telephoto astro-lens** & 4 pinned blue Martian-sunset photo prints | `H3 B-03` High-Temp Ceramics & Glass Lab | Benchtop basalt-spinning crucible, annealed glass coupons & **`BATCH #1–3` Martian rockwool plugs** |
| **H3** | **Owen "Ollie" Halvorsen** *(Can · Suits/Controls)* | `H3 B4` *(NE)* | `2700 K` dim hacker-amber · Faded olive duvet, heather-gray hoodie on chair | Vintage **75% mechanical keyboard**, SSD **media-server archive** & retro sci-fi stickers | `H3 B-04` Suits, Robotics & SMD Bench | Mounted **xEMU suit torso/bearing jig**, oscilloscope & **Player's 4-head doser A/B breadboard!** |

---

## HAB 1 — Meridian Site Services (Wave 1 Pioneers · `Ship 3`, 2035)

### 1. Nadya Koroleva — Lead Structural Builder & Acting Station Superintendent
- **A. Private Bedroom (`H1 Berth 1`, SW):**
  - *Lighting & Textiles:* Pragmatic **`3000 K`** warm-neutral desk lamp; dark charcoal duvet, heavy burnt-rust wool-blend throw, minimal slate rug. Zero frills, military-tidy bed corners.
  - *Walls & Cyrillic Touches (`D-030`):* Laminated **Arcadia Brick-Grid Structural Blueprint** taped flat above the desk with red grease-pencil tolerance circles and handwritten **Cyrillic margin notes** (*«ДОПУСК ±2 мм»*, *«ПРОВЕРИТЬ ШОВ»*); a single small creased photo of a Siberian winter bridge crew tucked into the monitor bezel, plus a worn Russian-edition structural mechanics handbook on her compact desk-left shelf.
  - *Desk & Local Craft:* Brushed stainless vernier calipers, a heavy **heirloom brass plumb-bob** resting on a salvaged lander-aluminum tray (`0 kg` Earth), a pair of scuffed leather work gloves hanging from a 3D-printed PEEK wall hook by the door caddy, and a stack of Meridian tenant lease binders she visibly resents (one binder has a sticky note: *"HQ WANTS 14 FORMS FOR ONE GASKET"*).
- **B. Office / Workspace (`H1 Merged Bay B-03+B-04` Full Machine, Fab & Nozzle Shop — Swapped per `D-030`!):**
  - *Core Equipment (`H1-FAB-01`, **`5,400 kg`** + `H1-HVAC-01`):* Upgraded to the full double-bay footprint (`44.5 m²`) housing a **full-size 5-axis CNC machining center** with chip conveyor, **floor-standing heavy drill press**, **twin bench/pedestal grinders**, **large heavy-gauge steel layout & weld worktables**, TIG/laser welder curtain, metal/PEEK 3D printer mid-print, hydraulic press, color-coded Al/Ti/SS bar-stock racks, `600 m³/hr` cyclonic basalt-dust & weld-fume snorkel extractor + `8-bar` oil-free air receiver, and a heavy **Lavacrete 3D-Printer Nozzle Rebuild Jig** with stenciled Cyrillic tool-drawer labels (*«СВЕРЛА»*, *«СОПЛА»*) and two crusted sintered-basalt nozzle tips soaking in cleaner.
  - *Whiteboard & Player Link:* Magnetic steel shop board tracking **Block 2 (`H4–H6`) Wall Layer Height & Roof Panel Cure Count** (`0/36 → 36/36`) plus a **"SHOP QUEUE"** corner listing **`H2 PLAYER — 6x FIXED-HEIGHT LED BRACKETS (PAID)`** beside a wire basket holding freshly milled aluminum brackets!

---

### 2. Callum "Cal" MacLeod — `500 V DC` Power Microgrid, Heavy Teleops & SCADA Lead
- **A. Private Bedroom (`H1 Berth 2`, NW):**
  - *Lighting & Textiles:* Crisp **`3200 K`** amber-neutral overhead dimmed low; steel-gray duvet with a folded **muted green-and-navy Scottish tartan wool throw** (`~0.8 kg` personal kit), dark charcoal rug.
  - *Walls:* Small weathered **North Sea offshore platform crew photo**, a laminated `500 V DC` Paschen-Safe Arc-Fault lockout-tagout card, and a tiny faded Saltire patch Velcroed above the nightstand.
  - *Desk & Local Craft:* Scuffed stainless insulated thermos (carryable between berth & NOC!), heavy ring-bound **FSP-1/2/3 Reactor & PMAD Wiring Manuals** on the desk-left shelf, a high-vis surveyor vest slung over the swivel chair, and a **polished dark Arcadia basalt cobble** used as a paperweight over utility printouts.
- **B. Office / Workspace (`H1 Bay B-01` Compact NOC/SOC + `H1 B-02` Utilities East — Swapped per `D-030`!):**
  - *Core Equipment (`H1-TEL-02`, `H1-SCAD-01`):* **`H1 Bay B-01` (`21.6 m²`)** is now the dedicated **Compact NOC / SOC & Heavy-Equipment Teleops Command Bay** *(replacing the removed upstairs `H1-TEL-01` common-area desk!)*, fitted with two curved low-latency dual-HOTAS + foot-pedal teleop rigs (`IPEx Excavator Pair`, `CON-HAUL-01`, `CON-PRT-01`), live wall telemetry board, and the `2× 42U` ruggedized SCADA/utility-metering/DTN server cluster (`H1-SCAD-01`) on a dedicated glycol coldplate. Adjacent **`B-02` East** houses `1 bar N₂` **arc-sealed `500 V DC` HVDC distribution breakers**, BESS cell-balance oscilloscope, and lockable red disconnect handles.
  - *Whiteboard & Player Link:* Hand-scrawled grease-pencil breakdown on the `B-02` breaker cabinet showing **Amortized FSP Reactor Cost → Live `$/kWh`** alongside a bar noting **`H2 AGRON PEAK: 4.0 kWe — SHIFT LEDS OFF-PEAK DURING PHASE 1 SINTERING!`**.

---

### 3. Mateo Delgado — Central Water/ECLSS & Pad-Side Sabatier Cryo-ISRU Lead
- **A. Private Bedroom (`H1 Berth 3`, SE):**
  - *Lighting & Textiles:* Warmest room in H1 (**`2700 K`** soft amber bedside glow); deep indigo-denim duvet, warm terracotta-and-sand striped throw, woven desert-tone rug.
  - *Walls:* Sun-faded postcard of **Corpus Christi Bay shrimp boats**, laminated `CO₂ + 4 H₂ → CH₄ + 2 H₂O` Sabatier stoichiometry quick-chart, and acoustic-guitar chord sheets pinned beside the desk.
  - *Desk & Local Craft:* **Carryable travel acoustic guitar** (`H1-LNG-01`, manifested `2.2 kg` — docks on a PEEK wall cradle here or travels with Mateo into H1 Lounge during evening rec!), studio over-ear headphones, a handwritten water mass-balance logbook, and two sintered Martian-brick coasters holding a ceramic mug.
- **B. Office / Workspace (`H1 B-02` Utilities West — Water/UPA/OGA + Sabatier Telemetry):**
  - *Core Equipment (`H1-WTR-01`, `H1-UPA-01`, `H1-CST-01`, `H1-OGA-01`):* `2 × 1,000 L` vertical stainless potable cisterns, `600 L` greywater surge tank, 3-stage RO/perchlorate ion-exchange rack, rotary **UPA Urine Distiller**, **OGA PEM Water Electrolyzer (`12 kg O₂/sol`)**, and a live secondary monitor displaying **Pad-Side Sabatier (`+100, +310`) LOX/LCH₄ tank pressures & Micro-Rodwell temp**.
  - *Whiteboard & Player Link:* A laminated water-budget board tracking **`H2 CHX TRANSPIRATION RETURN: 95% RECLAIMED`** right next to a bold red reminder sticker: **`1 AIRLOCK CYCLE = $X AMORTIZED O2 (RODWELL + OGA + FSP kWh) — CHECK SEALS!`** and a spare LiOH canister count (`CO₂ Scrubber Bounty` foreshadow!).

---

### 4. Dr. Samira Al-Mansoor — Flight Surgeon, ER Physician & Site Safety Compliance
- **A. Private Bedroom (`H1 Berth 4`, NE):**
  - *Lighting & Textiles:* Clean, calm **`4500 K`** neutral-white lighting with a warm `2900 K` bedside reading sconce; immaculate crisp off-white linen duvet, neatly folded deep navy-slate throw, spotless floor with zero stray clutter.
  - *Walls:* Framed **McMurdo Station Winter-Over patch** beside a Houston Level-1 Trauma ER residency photo and a crisp laminated **Arcadia Radiation Dose & `0.38 g` Bone-Density Countermeasure Schedule**.
  - *Desk & Local Craft:* Carryable coiled black stethoscope draped neatly over a PEEK hook (moves with her to `MED M-01` during clinic hours), color-coded medical compliance binders on the desk-left shelf, compact electronic tablet on stand, ceramic teacup (mint tea sachets in a tiny airtight tin), and a small **plastic-free 3D-printed desk organizer**.
- **B. Office / Workspace (`H1 MED M-01` Positive-Pressure Glass ER / Trauma Bay):**
  - *Core Equipment (`H1-MED-01`, `1,850 kg` + `H1-HVAC-01`):* Sealed `+15 Pa` positive-pressure sliding glass/titanium entry door isolating it from shop dust; articulated stainless/composite trauma exam bed, multi-parameter vitals monitor, dedicated medical-grade `O₂` wall manifold, portable handheld ultrasound dock, blood-panel centrifuge, locked glass-front pharma vault, medical mini-autoclave, and eyewash station.
  - *Whiteboard & Player Link (`D-030` Neutral Placeholder):* A clean, **neutral placeholder Clinical & Site-Safety Compliance Board** (blank/baseline crew wellness grid, `0.38 g` countermeasure compliance checkboxes, SPE radiation-dosimeter log columns, and Perchlorate Brine Safety Sign-Off checklist — ready to populate dynamically once live crew-nutrition & health telemetry systems come online, with zero premature hardcoded spoilers!).

---

## HAB 2 — Life Sciences, Field Geology & Agronomy (Wave 2 · `Ship 4`, 2037)

*(Note: **The Player** occupies **`H2 Berth 4` (NE)** and **`H2 B-04` Agronomy Lab** right next to the basement stair — kept clean/customizable with Dr. Harlan Reeves' laminated pH card & chipped TIST mug!)*

### 5. Dr. Tessa Lindholm — Analytical Geochemist *(Existing Rig `tessa_rig.glb` — `H2 Berth 1`, SW)*
- **A. Private Bedroom (`H2 Berth 1`, SW — Canonical Rig Berth!):**
  - *Lighting & Textiles:* Clean **`4200 K`** Nordic daylight balance; crisp oatmeal-linen duvet, pale eucalyptus-sage ribbed knit throw, light birch-toned woven rug. Immaculate morning-routine order (matches her existing wake/shower/vanity routine!).
  - *Walls:* Minimalist framed print of **Swedish autumn birch woods & red apples**, a crisp periodic table of Martian evaporite ions (`ClO₄⁻`, `SO₄²⁻`, `Ca²⁺`, `Mg²⁺`), and a neat running-pace log card for H1's T2 treadmill.
  - *Desk & Local Craft:* Her prized **gooseneck pour-over coffee kettle & ceramic V60 dripper** (`H2-LABB-01` manifest note!), a tiny glass jar of dried sourdough starter flakes labeled `"SOL 1 MOTHER"`, and neatly aligned analytical notebooks with micron-tip pens.
- **B. Office / Workspace (`H2 B-02` Analytical Geochemistry & Water Assay Lab):**
  - *Core Equipment (`H2-LABB-01`, `1,250 kg`):* Benchtop **ICP-OES plasma spectrometer**, **Ion Chromatograph (IC)** with autosampler carousel, enclosed micro-analytical balance on a vibration-damped basalt slab, compact ducted fume hood, and amber glass bottles of perchlorate & brine standards.
  - *Whiteboard & Player Link:* Crisp ion-calibration curves + a stainless **Sample Drop-Off Tray** right inside the door holding labeled 50 mL Falcon tubes (`"H2-RES-A pH CHECK"`, `"H2-RES-B Ca2+ LOCKUP?"`, `"MEI BASALT WOOL BATCH #1 LEACHATE — pH 8.9!"`) and jars of recrystallized **local Martian gypsum (`CaSO₄`) & kieserite (`MgSO₄`)**!

---

### 6. Dr. Keiko Takahashi — Bioregenerative Ecology & Microbial Bio-ECLSS
- **A. Private Bedroom (`H2 Berth 2`, NW):**
  - *Lighting & Textiles:* Quiet, contemplative **`2800 K`** warm lantern-like desk glow; deep indigo duvet with subtle geometric *sashiko*-inspired stitching, soft moss-green wool throw, tatami-textured pale woven mat beside the bed.
  - *Walls (`D-030` Calligraphy Art):* A lightweight **Japanese *shodō* calligraphy hanging scroll/print** (bold sumi-ink kanji — e.g., *生 / Sei*, "life / growth", mounted on slim cedar dowels) as the visual anchor beside delicate hand-inked **rhizosphere & root-nodule botanical sketches** pinned with tiny brass magnets and a small black-and-white print of Kyoto cedar moss gardens.
  - *Desk & Local Craft:* A **sealed borosilicate micro-terrarium flask** containing a tiny living clump of Earth *Bryum* moss & damp charcoal under a 1 W mini-LED (her personal talisman of a living Mars — `< 0.4 kg`!), a cast-resin teacup, fountain-pen ink bottle, and worn paperback ecology texts on her desk-left shelf.
- **B. Office / Workspace (`H2 B-01` SynBio, Defined Mars Media & Bio-ECLSS Lab):**
  - *Core Equipment (`H2-LABA-01`, `1,150 kg` + `H2-UTL-01`):* Twin glowing **anaerobic perchlorate-reduction bioreactors** (*Dechloromonas* consortia), orbital incubator-shaker, Class-II biosafety cabinet w/ `-15 Pa` room exhaust, glycol-cooled `-80 °C` biological cryo-freezer, stacked Petri dishes of Pioneer Labs-style **Defined Mars Media (DMM)**, and sealed dark-brown regolith-compost digestion jars.
  - *Whiteboard & Player Link:* A **Habitat Spore & Air-Quality Biofilm Monitor** (flags root-rot / *Pythium* spikes in H2!), plus a clearly labeled **`H2 AGRONOMY ROOT & STEM COMPOST BIN`** beside the door where your harvested lettuce roots turn into dark living Martian proto-soil and recovered nutrient tea!

---

### 7. Dr. Kwame Mensah — Planetary Field Geologist & Igneous Petrologist
- **A. Private Bedroom (`H2 Berth 3`, SE):**
  - *Lighting & Textiles:* Warm **`3100 K`** library glow; rich espresso-brown duvet, warm ochre-gold woven throw with bold geometric trim, dark rust-patterned rug that cleverly hides faint iron-oxide dust!
  - *Walls:* Large printed **NASA MRO HiRISE Arcadia Planitia Topographic Map** covered in colored pushpins marking plagioclase-basalt outcrops and Bullseye Ice Crater traverses, plus a framed geological thin-section polarized-light print (looks like stained glass!).
  - *Desk & Local Craft:* A **magnetic wooden travel chess set** left mid-game on the desk corner (ongoing correspondence match with Ollie & Nadya!), a jeweler's 10× brass hand lens on a lanyard, and a tidy line of 5 striking **Arcadia basalt & vesicular scoria hand specimens** (`0 kg` Earth!).
- **B. Office / Workspace (`H2 B-03` Planetary Field Geology & Petrology Core Lab):**
  - *Core Equipment (`H2-LABC-01`, `1,000 kg`):* Enclosed wet **thin-section rock saw**, **polarizing petrographic microscope** outputting rainbow mineral-crystal images to a monitor, handheld **XRF/XRD mineral analyzer** in charging dock, sieve shaker stack, and vertical stainless core-tube racks.
  - *Whiteboard & Player Link:* A **"BASALT WOOL FEEDSTOCK SCORECARD"** (`FeO% vs. CaO+Al₂O₃ Melt Viscosity`) with sample crates stacked neatly by the door tagged **`HIGH-PLAGIOCLASE BASALT + CARBONATE FLUX → FOR MEI (H3 B-03) & PLAYER ROCKWOOL TRIALS`**!

---

## HAB 3 — Applied Frontier Engineering (Wave 2 · `Ship 4`, 2037)

### 8. Dr. Elena Reyes — Aerospace Human Factors & Behavioral Scientist
- **A. Private Bedroom (`H3 Berth 1`, SW):**
  - *Lighting & Textiles:* Inviting **`3000 K`** warm circadian-tunable lamp (she tests her own sleep lighting!); warm dusty-clay duvet, cream waffle-knit throw, soft oatmeal rug.
  - *Walls:* A cheerful collage of **12 candid instant-print crew photos** (including Wave 1 builders grinning over their first H2 butterhead salad!), a sleek circadian-rhythm sine-wave chart, and a hand-drawn H3 Tabletop Leaderboard (`Elena: 7 | Mei: 6 | Kwame: 5 | Ollie: 4`).
  - *Desk & Local Craft:* Compact travel boxes of **3 classic Euro strategy board games** stacked neatly on the overhead bookcase (`~2.4 kg` total — zero bulky boxes, packed in fabric pouches!), an analog sand timer, journal & colored highlighters, and a pair of blue-light-blocking glasses.
- **B. Office / Workspace (`H3 B-01` Aerospace Human Factors & Behavioral Science Lab):**
  - *Core Equipment (`H3-HFS-01`, `950 kg`):* Dual-screen **cognitive reaction & PVT testing booth**, wrist-actigraphy charging dock, benchtop **salivary-cortisol ELISA reader**, programmable **circadian light-spectrum hemisphere**, and ergonomic xEMU glove-fatigue force gauges.
  - *Whiteboard & Player Link:* A prominent scatter plot titled **`FRESH PRODUCE & BIOPHILIA ROI (AEGIS UNDERWRITER STUDY)`** showing crew cortisol dropping and cognitive test scores rising on weeks when **H2 Galley fresh lettuce/tomatoes** are stocked — directly justifying her paid **`$` research stipends** to the Player!

---

### 9. Dr. Lukas Weber — Planetary Geophysicist, Glaciologist & Space-Weather Forecaster
- **A. Private Bedroom (`H3 Berth 2`, NW):**
  - *Lighting & Textiles:* Crisp, cool-neutral **`4600 K`** overhead + focused `3200 K` reading spotlight; dark graphite-charcoal duvet, ice-blue technical-fleece throw, spare geometric slate rug. Minimalist, disciplined, ultra-functional.
  - *Walls:* Wide panoramic print of a **SHARAD Mars orbital radar subsurface ice cross-section** (glowing blue glacier lens beneath Arcadia Planitia!), a small postcard of the Bavarian Alps, and a laminated **Solar Cycle 26–27 Flare Probability Chart**.
  - *Desk & Local Craft:* An anodized **alpine climbing carabiner** clipping his EVA keys to the desk frame, a precision barometric/weather desk display mirroring the `6 m` Met Mast (`+56, -12`), a heavy stoneware mug, and neatly stacked German/English glaciology journals.
- **B. Office / Workspace (`H3 B-02` Geophysics, Subsurface Glaciology & Space-Weather Bay):**
  - *Core Equipment (`H3-GEO-01`, `1,150 kg`):* Dual-screen **Ground-Penetrating Radar (GPR) Aquifer Mapping Desk** displaying `25 m` buried ice depth contours (`Piqueux 2019`), 3-axis seismic geophone logger, and a dramatic **Live Space-Weather & Solar-Magnetograph Wall** glowing amber/green with X-ray flare flux, `τ` dust opacity, and a big **`48-HR SPE STORM ALERT`** status strip!
  - *Whiteboard & Player Link:* Forecast board listing **`DUST TAU (τ) OUTLOOK -> ROSA SOLAR DROP WARNING (NOTIFY CAL & H2 AGRONOMY)`** and **`NEXT SPE WINDOW: VERIFY H2 AUTOMATION BEFORE STORM HAVEN`** — visually anchoring your Act II Solar Storm Gauntlet!

---

### 10. Lin Mei-Hua ("Mei") — Materials Scientist: Basalt Ceramics, Rockwool & Sintered Glass
- **A. Private Bedroom (`H3 Berth 3`, SE):**
  - *Lighting & Textiles:* Warm **`3200 K`** gallery-accent lighting; deep **Martian twilight-cobalt duvet**, single vivid burnt-amber accent pillow, charcoal geometric rug.
  - *Walls:* **Four stunning matte-printed Martian twilight astrophotography shots** she took herself (blue-tinted Arcadia sunset over the East Escarpment, Phobos transiting the Milky Way, frost on the ROSA wings!) taped in a clean 2×2 gallery grid, beside a silicate phase-equilibrium ternary diagram.
  - *Desk & Local Craft:* Her **compact mirrorless camera + jury-rigged 300 mm telephoto astro-lens** (`~1.6 kg` personal kit) resting on a PEEK-printed lens cradle, a tiny row of **3 iridescent annealed Martian basalt-glass marbles** (`0 kg` Earth!) catching the lamp light, and a ceramic tea tumbler.
- **B. Office / Workspace (`H3 B-03` High-Temp Basalt Ceramics, Spun Mineral Wool & Glass Lab):**
  - *Core Equipment (`H3-MAT-01`, `1,850 kg`):* Shielded **benchtop `1600 °C` basalt-melting & centrifugal fiber-spinning crucible** (high-temp alumina refractory bricks, thermocouple readout), compact **microwave sintering test kiln**, digital **tensile & porosity tester**, and a backlit rack of **sintered translucent Martian glass coupons** (Era 2 greenhouse glazing prototypes!).
  - *Whiteboard & Player Link:* Directly beside the kiln sits a clearly labeled **3-Tray Rockwool Iteration Rack** (`"BATCH #1: 60% GLASS SHOT — FAIL"`, `"BATCH #2: HIGH ALKALINE LEACH — TESSA TESTING"`, **`"BATCH #3: +8% CaCO₃ FLUX — READY FOR H2 PLAYER TRIAL!"`**) plus bundled **chopped basalt-fiber rebar** samples for Nadya's Block 2 walls!

---

### 11. Owen "Ollie" Halvorsen — EVA Suits, Robotics & Embedded Controls Technician
- **A. Private Bedroom (`H3 Berth 4`, NE):**
  - *Lighting & Textiles:* Cozy dim **`2700 K`** amber-lamp glow (classic nocturnal engineer den); faded olive-drab duvet, soft heather-gray fleece hoodie permanently draped over the swivel chair, dark utilitarian rug.
  - *Walls:* Vintage **retro-sci-fi film festival mini-posters** (*2001*, *Solaris*, *Alien* — ultra-light Tyvek prints!) and a laminated **Pinout Diagram for the STM32/CAN-Bus Peristaltic Controller**.
  - *Desk & Local Craft:* A beloved **custom 75% mechanical keyboard** with muted tactile switches (`~1.1 kg`), a tiny brushed-aluminum **8 TB NVMe Local Outpost Media Server** blinking soft green LEDs (holding the crew's classic films/music!), a precision Wiha micro-screwdriver roll, and a chipped enamel Canadian-flag camping mug.
- **B. Office / Workspace (`H3 B-04` EVA Suits, Robotics & Precision Controls Bench):**
  - *Core Equipment (`H3-EVA-01`, `1,550 kg`):* Clean-zone **xEMU spacesuit torso & waist-bearing maintenance stand** (dust-seal inspection magnifier, vacuum grease gun, spare wrist-disconnect O-rings), **rover/IPEx actuator torque test rig**, anti-static ESD mat with **hot-air SMD rework station, 4-channel digital oscilloscope, logic analyzer**, and neatly labeled resistor/IC organizer drawers.
  - *Whiteboard & Player Link:* Right on his front ESD bench sits an **open-chassis 4-Head Peristaltic Doser Controller PCB wired to a live breadboard & OLED** with a yellow sticky note: **`"H2 PLAYER DOSER v2.0 — PHASE-AWARE PART A/B FRUITING RATIO + SPE FAILSAFE!"`** plus a coiled **EMI-shielded EC/pH probe harness** ready for pickup!

---

## Manifest & Mass Reconciliation (`docs/MANIFEST.csv` — Reconciled under `D-030`!)

- **Berth Furniture & Library Mass Trim (`D-030`):** Standard berth furniture trimmed from `370 → 290 kg/berth` (1 compact shelf left of desk + compact door caddy: saves `-320 kg` Ship 3, `-640 kg` Ship 4) and redundant duplicated physical book sets trimmed from `187 kg → 75.4 kg` (`100` curated vols across `H1–H3`).
- **H1 NOC ↔ Shop Swap & Common Teleops Removal (`D-030`):** Upstairs `H1-TEL-01` removed (`-215 kg` Ship 3), `H1-TEL-02` & `H1-SCAD-01` moved to `H1 Bay B-01 (Compact NOC/SOC)`, and `H1-FAB-01` expanded to `5,400 kg` inside `H1 Merged Bay B-03+B-04 (Full Machine & Nozzle Shop)` — keeping Ship 3 at **`85,251.5 kg` (`85.3%`)** and Ship 4 at **`90,320.0 kg` (`90.3%`)** including all approved `HAB_INTERIOR_UTILITIES_AUDIT.md` safety utilities!
- **Personal Mementos & Carryable Props (`~1–4 kg` per crew):** Covered 100% inside each crewmember's already-manifested **`40 kg` IVA Suit & Personal Flight Kit** (`CRW-W1-01`, `CRW-W2-01`).
- **Local Zero-Earth-Mass Martian Craft (`0 kg` Earth Cap):** Basalt cobble paperweights, annealed basalt-glass marbles, sintered brick coasters, 3D-printed PEEK hooks/cradles, and salvaged lander-aluminum trays use local ISRU material or `H1-FAB-01` scrap.

---

## Approved Phased Implementation Order (`D-030`)

1. **Berth Assignments Locked:** `H1`: B1 Nadya, B2 Cal, B3 Mateo, B4 Samira · `H2`: B1 Tessa *(existing rig)*, B2 Keiko, B3 Kwame, B4 Player · `H3`: B1 Elena, B2 Lukas, B3 Mei, B4 Ollie.
2. **Rollout Sequence:**
   - **Pass 1:** **Hab 1** (NOC↔Shop swap, remove upstairs `H1-TEL-01`, trimmed berths, Cyrillic & shop upgrade, neutral `MED M-01` board)
   - **Pass 2:** **Hab 2** (Player's own hab — `Tessa`, `Keiko` w/ calligraphy scroll, `Kwame` berths + Labs `B-01..B-03`)
   - **Pass 3:** **Hab 3** (`Elena`, `Lukas`, `Mei`, `Ollie` berths + Labs `B-01..B-04` w/ `H3-UTL-01` safety utilities)
