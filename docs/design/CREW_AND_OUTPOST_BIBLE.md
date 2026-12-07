# Crew & Outpost Bible — Watney Protocol

> **Status:** Working Rough Draft v0.1 — **For Creative Director Review** (`docs/AGENT_GUIDE.md`, `D-006`).  
> Nothing in this document is locked until the director signs off. Names, nationalities, personalities, sponsor details, and incentive mechanics are concrete proposals meant to spark fast iteration.

---

## 1. Outpost Premise & Spatial Architecture

### Grounding Tenets
- **Tone references:** Kim Stanley Robinson's *Red Mars* (competence, craft pride, quiet awe at Mars, lived-in friction between specialists), Andy Weir's *The Martian* (hardware pragmatism, dark problem-solving humor), and real NASA **CHAPEA / DRA 5.0** mission architecture.
- **Alpha window (`D-004`):** Covers roughly **Arrival → Next Earth Shipment (~26 months / ~760–780 sols)**. No multi-colony politics, no genetics program, and no melodramatic survival starvation on Day 1 (`D-007`). The outpost has dry rations and baseline consumables — the real tension is **proving repeatable closed-loop agronomy, protecting finite water/power/consumables, fighting crew menu fatigue, and earning science/cargo credibility before the next transfer window closes.**
- **Sponsoring institution (`D-015`):** The Player's agronomy seat, lab hardware, and experimental protocol queue (`TIST-SOP-101` through `202+`) are sponsored by the **Texas Institute for Science and Technology (TIST)**.

### How the Physical Layout Drives Outpost Life
The outpost consists of **three aligned 2-story 3D-printed lavacrete habs** spaced 30 m center-to-center (`docs/art/HAB_PROGRAM.md`, `site_builder.gd`), linked underground by **pressurized circular Martian-brick basement tunnels** (2.34 m headroom, motion-lit):

```
   WEST (x = -30 m)                CENTER (x = 0 m)                 EAST (x = +30 m)
┌──────────────────────┐       ┌──────────────────────┐       ┌──────────────────────┐
│       HAB 1 (H1)     │       │   HAB 2 (H2 PLAYER)  │       │       HAB 3 (H3)     │
│ Heavy Infra, First   │       │ (Micro)Biology, Life │       │ Compute, Autonomy,   │
│ Arrivals & Medical   │       │ Sciences & Agronomy  │       │ Telemetry & Comms    │
│ (4 Crew)             │       │ (Player + 3 Crew)    │       │ (4 Crew)             │
├──────────────────────┤       ├──────────────────────┤       ├──────────────────────┤
│ Basement: Fab Shop,  │═══════│ Basement: 3 Bio Labs │═══════│ Basement: Server     │
│ ECLSS, Power, Medbay │ Brick │ + Player Agronomy    │ Brick │ Core, Robotics, SMD, │
│                      │Tunnel │ (next to stair)      │Tunnel │ RF/Optics Bay        │
└──────────────────────┘       └──────────────────────┘       └──────────────────────┘
```

**Why this layout is narrative gold:**
1. **H2 is the physical crossroads of Mars.** Anyone walking from H1 to H3 *must* walk through H2's basement spine — right past the Player's Agronomy Lab next to the stair. The hum of peristaltic pumps, warm white LED glow, steam autoclave hiss, and smell of damp rockwool and fresh greens become a daily sensory landmark for the whole crew.
2. **Natural cultural zoning.** Each 4-person hab shares 2 back-to-back hygiene pods, 4 private berths, a West lounge/teleops area, an East galley/dining space, a +Z EVA airlock, and a basement storm haven. Living together in pods of four creates distinct hab personalities — and a healthy, human cross-hab banter.
3. **Two-wave arrival history.** Hab 1 landed first (prior synodic window or advance staging wave), commissioned power and ice-mining ISRU, printed all three lavacrete shells, and laid the sintered Martian-brick basement tunnels. Hab 2 and Hab 3 arrived together on the current transfer window (**Sol 1**) to bring full life-science and autonomous-operations capacity online.

---

## 2. Outpost Roster At a Glance (12 Crew)

| Hab | Role / Specialty | Working Name | Age / BG | Inspiration / Notes |
|---|---|---|---|---|
| **H1** | Lead Civil & Structural Engineer (H1 Steward) | **Nadya Koroleva** | 44, F (Rus-Kazakh) | Nadia Cherneshevsky homage; built the habs & tunnels |
| **H1** | Flight Surgeon & ER Physician | **Dr. Samira Al-Mansoor** | 41, F (Jord-Am) | Trauma/EVA doctor stationed beside primary airlock |
| **H1** | ECLSS & Water-Reclamation Engineer | **Mateo Delgado** | 36, M (Mex-Am) | Controls DI water, greywater recovery & CO₂ scrubbers |
| **H1** | Power, ISRU & Heavy Equipment Lead | **Callum "Cal" MacLeod** | 39, M (Scottish) | Fission/solar power ceiling, battery buses, excavators |
| **H2** | **Agronomist / Hydroponics Lead (PLAYER)** | *(Player)* | — | TIST-sponsored; runs basement Agronomy Lab by stair |
| **H2** | Bioregenerative Ecology & SynBio Lead | **Dr. Keiko Takahashi** | 43, F (Japanese) | Grounded Hiroko Ai homage; DMM / regolith bioremediation |
| **H2** | Analytical Chemist (Regolith & Water Assay) | **Dr. Tessa Lindholm** | 34, F (Swedish) | **Existing 3D rig (`tessa_rig.glb`, H2 Berth 1) in `110cf09`** |
| **H2** | Env. Microbiologist & Bio-ECLSS Researcher | **Dr. Kwame Mensah** | 32, M (Ghan-Brit) | Habitat microbiome, biofilms, root-rot/mold watchdog |
| **H3** | Outpost Systems Architect & Comms/DTN Lead | **Priya Subramanian** | 35, F (Ind-Am) | Local compute cluster, optical lasercomm, TIST uplinks |
| **H3** | Autonomy, Rover Fleet & Teleops Engineer | **Devon Kowalski** | 29, M (Pol-Am) | Ice-drill bots, dust wipers, rovers, exterior telemetry |
| **H3** | Embedded Firmware & Sensor-Mesh Engineer | **Owen "Ollie" Halvorsen** | 38, M (Canadian) | Maintains Lab PC & 4-head peristaltic doser firmware |
| **H3** | Optical Comms, RF & Instrumentation Engineer | **Lin Mei-Hua ("Mei")** | 33, F (Taiw-Am) | Laser terminal, PAR spectrometer, thermal diagnostics |

---

## 3. Hab 1 — Heavy Infrastructure, First Arrivals & Medical ("West End")

### Hab Culture & Atmosphere
Smells faintly of sintered basalt dust, hydraulic oil, hot aluminum shavings, and brutally strong coffee. Hab 1 is the oldest inhabited structure on site — the first walls printed, the first airlock cycled, the first floor scuffed by EVA boots. Its crew takes fierce quiet pride in keeping the pressure hulls tight and the lights on. They have zero patience for Earth-side bureaucracy or fragile academics, and total loyalty to anyone who respects hardware, cleans up their own mess, and delivers real work.

**H1 Basement Bays:** Machine Shop & Additive Fab · ECLSS & Water-Reclamation Core · Power & ISRU Switchgear · **Trauma Medbay** (placed directly below H1's primary EVA airlock so an injured crewmember never has to be carried through a narrow basement tunnel).

### Crew Profiles

#### 1. Nadya Koroleva — Lead Civil & Structural Engineer *(H1 Steward)*
- **Background:** 44, Russian-Kazakh structural and cold-regions construction engineer (ex-Siberian LNG & Antarctic traverse infrastructure). Landed with the H1 first-arrival team; oversaw the 3-axis lavacrete gantry extrusion of H1, H2, and H3 and personally supervised every keystone arch of the sintered-brick tunnels.
- **Personality *(Nadia Cherneshevsky homage)*:** Pragmatic, warm, blunt, fiercely competent, deeply satisfied by well-made joints and clean tolerances. Has a scar across her left knuckles from an Arctic crane shackle and an allergic reaction to 40-page mission committees. Speaks gently to stressed rookies and mercilessly to badly designed gaskets.
- **Hook to the Player:** Gatekeeper of H1's machine shop and spare mechanical fittings (brackets, bulkhead connectors, custom mounting rails, drainage manifolds). She couldn't care less about your TIST impact factor — she cares that your reservoirs don't leak onto her precast floor deck, and she *adores* crisp fresh lettuce after a six-hour airlock seal inspection.

#### 2. Dr. Samira Al-Mansoor — Flight Surgeon & ER Physician
- **Background:** 41, Jordanian-American emergency physician; a decade in a Houston Level-1 trauma center plus an Antarctic winter-over at McMurdo before Mars selection.
- **Why H1:** Heavy construction, high-voltage switchgear, pressurized vessels, and frequent EVAs create real trauma risk (crush injuries, thermal/electrical burns, decompression events, perchlorate dust exposure). Having an ER doctor embedded with the heavy-infra crew is non-negotiable mission design.
- **Personality:** Unshakeable calm, dry gallows humor, obsessively organized medbay. Tracks crew vitals, sleep architecture, blood micronutrient trends, and psychological morale without making people feel like lab rats.
- **Hook to the Player:** Around Sol 60–120, shelf-stable rations trigger real NASA-documented **menu fatigue** and subtle micronutrient/folate/vitamin-C dips. To Samira, your lettuce, tomatoes, and potatoes aren't gourmet luxuries — they're **preventative medicine**. She's also a strict biosecurity ally who backs up your steam-autoclave discipline ("Keep *Pseudomonas* out of my drinking water and I'll sign off your extra lab time").

#### 3. Mateo Delgado — ECLSS & Water-Reclamation Engineer
- **Background:** 36, Mexican-American former offshore desalinator and nuclear secondary-loop technician from Corpus Christi, TX.
- **Personality:** Easygoing, warm, musical (keeps a travel acoustic guitar in H1's lounge), quietly vigilant about one sacred thing: **the water mass balance**. Can diagnose a cavitating pump two rooms away by sound alone.
- **Hook to the Player:** Your most direct daily resource partner. Every liter of DI water you draw for Hoagland reservoirs comes from Mateo's ice-melt/RO loop, and every liter of crop transpiration gets reclaimed by H2's dehumidifiers. Dump high-EC spent nutrient carelessly into greywater and you'll earn a stern visit; prove tight water accounting and Mateo becomes your fiercest advocate for expanded water allocation.

#### 4. Callum "Cal" MacLeod — Power Systems, ISRU & Heavy Equipment Lead
- **Background:** 39, Scottish former North Sea subsea electrician and autonomous-mining haulage tech.
- **Personality:** Gruff, laconic, permanently wearing grease-smudged utility coveralls, secretly soft-hearted. Loves driving the pressurized excavator himself and carries on a running affectionate feud with H3's autonomy team whenever they push an unannounced traction-control patch to his rover.
- **Hook to the Player:** Holds the keys to the outpost's **kilowatt budget** (fission microreactors + solar array + battery reserves during dust storms). High-PPFD grow lights and steam autoclaves draw real power. Earn Cal's respect (and bribe him with roasted Norland potatoes that remind him of Aberdeen), and he'll gladly pull a dedicated 20A circuit to let you scale up your basement racks.

---

## 4. Hab 2 — Player's Hab: (Micro)Biology, Life Sciences & Agronomy ("The Wet Lab")

### Hab Culture & Atmosphere
Slightly more humid than H1 or H3, lit by crisp neutral-white lab bars, smelling faintly of 70% ethanol, autoclaved media, damp rockwool, and green leaves. Because H2 sits in the middle (`x = 0 m`), H1 and H3 crew constantly pass through the basement spine — pausing by the stair to peek through the doorway at whatever is growing under your LEDs. Upstairs, H2's East galley naturally becomes the outpost's favorite evening hangout the moment fresh harvests start showing up in the crisper.

**H2 Basement Labs (`docs/art/HAB_PROGRAM.md`):**
- **Crew Lab A:** Bioregenerative Ecology & Synthetic Microbiology *(Dr. Keiko Takahashi)*
- **Crew Lab B:** Analytical Geochemistry, Regolith & Water Assay *(Dr. Tessa Lindholm)*
- **Crew Lab C:** Environmental Microbiology & Bio-ECLSS *(Dr. Kwame Mensah)*
- **Player Lab (next to stair):** TIST Controlled-Environment Agriculture & Hydroponics *(The Player)*

### Crew Profiles

#### 5. The Player — TIST Agronomist & Hydroponics Lead *(Player Lab, H2)*
- **Mandate:** Sponsored by the **Texas Institute for Science and Technology (TIST)** to validate repeatable, closed-loop food production before the next Earth resupply window.
- **Progression (`D-007`, `D-016`):** Moves from teaching baseline **Waldmann's Green butterhead lettuce** (NFT racks + 4-head peristaltic automation, `SOP-101..103`) → **Red Robin dwarf tomato** (DWC buckets, blossom-end rot & root management, `SOP-201`) → **Norland potato** (air-gap DWC, tuber hypoxia/lenticel physics, `SOP-202`), building transferable real-world hydroponics mastery.

#### 6. Dr. Keiko Takahashi — Bioregenerative Ecology & SynBio Lead *(H2 Lab A)*
- **Background:** 43, Japanese microbial ecologist and astrobiologist. Worked on real-world Mars biomanufacturing concepts (Pioneer Labs-style **Defined Mars Media**, perchlorate-reducing *Dechloromonas* consortia, nitrogen-fixing endophytes, and regolith-to-soil bioremediation).
- **Personality *(grounded Hiroko Ai homage)*:** Quietly intense, unhurried, deeply observant, with a rare dry humor that surfaces when people talk about Mars as "dead rock." *Zero mystical cult tropes* — she is a rigorous bench scientist whose passion happens to be borderless: she believes sterile hydroponics keeps astronauts alive for two years, while living regolith ecology is what lets humanity stay for two hundred.
- **Hook to the Player:** Your philosophical foil and closest long-term scientific collaborator. You chase clean, predictable, sterile-root yields for TIST's immediate SOPs; Keiko studies how to compost your spent roots, pruned lettuce leaves, and autoclave waste into detoxified Martian soil. She'll ask for your organic trimmings and failed-batch samples — and quietly plant the big Mars-scale questions in your head without pushing into post-Alpha politics.

#### 7. Dr. Tessa Lindholm — Analytical Chemist: Regolith & Water Assay *(H2 Lab B · Berth 1)*
- **Continuity note:** **Already modeled and animated as the first H2 NPC rig** (`tessa_rig.glb`, 34, F, Scandinavian/European, dark-blonde hair, 1.68 m, athletic astronaut build, H2 Berth 1 morning routine) in commit `110cf09`. Casting her as H2's Analytical Chemist matches her age, title, uniform, and berth seamlessly — subject to director confirmation.
- **Background:** 34, Swedish analytical chemist specializing in ion chromatography, ICP-OES trace-element analysis, and Martian perchlorate/brine chemistry.
- **Personality:** Crisp, methodical, dry Scandinavian wit, a relentless morning-routine creature (first up in Berth 1, immaculate bench, deeply serious about pour-over coffee and sourdough fermentation). Privately misses crisp autumn apples and pine woods.
- **Hook to the Player:** Your next-door troubleshooting lifeline. She assays Mateo's melted subsurface ice before it enters potable storage — and when your handheld EC/pH probes drift or your nutrient chemistry throws a strange deficiency (calcium lockup, nitrate pH climb, precipitation), Tessa can run a precise 50 mL ion assay on your reservoir and roast you gently if you skipped buffer calibration.

#### 8. Dr. Kwame Mensah — Environmental Microbiologist & Bio-ECLSS Researcher *(H2 Lab C)*
- **Background:** 32, Ghanaian-British microbiologist focused on closed-habitat air/water biofilms, fungal control, and supplemental microalgae O₂/CO₂ scrubbers.
- **Personality:** Warm, gregarious, cluttered notebook, undefeated at hab chess, serves as H2's natural social bridge between H1's wrench-turners and H3's terminal-dwellers. Runs Friday movie night in H2's West lounge.
- **Hook to the Player:** Your sanitation and root-health watchdog. He monitors airborne spore counts and water-loop bacteria across H2 — if your potato tubers sit submerged too long (soft rot) or a reservoir runs warm and anoxic, Kwame's air samplers pick it up fast. Also the crew's most enthusiastic taste-tester whenever fresh produce hits the H2 kitchen.

---

## 5. Hab 3 — Compute, Autonomy, Telemetry & Comms ("The Rack" / "East End")

### Why a 12-Person Mars Outpost *Genuinely* Needs 4 "IT Nerds"
In hard sci-fi, Hab 3 isn't a Hollywood hacker lair — it's an absolute engineering necessity dictated by orbital mechanics and physics:

1. **No Cloud on Mars (4–22 Minute One-Way Light Delay + Blackouts):** Round-trip latency to Earth is 8–44 minutes, plus a ~2-week **solar conjunction blackout** every 26 months. Mission control cannot cloud-host SCADA, troubleshoot a stalled valve in real time, or teleoperate surface equipment. The outpost must run an **autonomous local datacenter and flight-software stack**.
2. **Safety-Critical SCADA, Historian & Cosmic-Ray Maintenance:** Hundreds of hab sensors — pressure, O₂/CO₂, power inverters, water conductivity, radiation dosimeters, and *the player's own Lab PC + 4-head peristaltic dosing controller* — feed a ruggedized on-site compute cluster. Cosmic rays flip bits, flash wears out, sensors drift, and someone has to maintain local storage, time-series historians, and air-gapped safety PLCs.
3. **Deep-Space Optical Lasercomm & Delay-Tolerant Networking (DTN):** Getting gigabytes of high-res science data (including the player's TIST agronomy telemetry) back to Earth requires maintaining an active optical lasercomm terminal pointed at Martian relay satellites, managing Ka-band fallbacks, and curating NASA-style **Bundle Protocol (DTN)** uplink queues.
4. **Autonomous Surface Fleet & Teleops:** Twelve humans cannot spend half their week in EVA suits sweeping dust off solar arrays or hauling ice cores. H3 operates, repairs, and codes the **autonomous & teleoperated surface fleet** — ice-drill rigs, regolith haulers, electrostatic solar-dust bots, exterior inspection drones, and remote weather/seismic masts.

### Hab Culture & Atmosphere
Slightly warmer than H1 or H2 because waste heat from the basement server racks is deliberately routed into H3's thermal loop (running joke: East End is the only hab where you don't need a fleece in winter). Soft white noise of rack blowers, click of mechanical keyboards, color-coded zip ties everywhere, fierce tabletop board-game nights, and a lovingly maintained local media/wiki archive.

**H3 Basement Bays:** Compute Core & DTN Comms Vault · Robotics & Teleops Bench · Embedded Firmware & SMD Rework Lab · RF, Optics & Instrumentation Bay.

### Crew Profiles

#### 9. Priya Subramanian — Outpost Systems Architect & Comms/DTN Lead *(H3 Steward)*
- **Background:** 35, Indian-American former JPL flight-software and Delay-Tolerant Networking engineer.
- **Personality:** Sharp, unflappable, deadpan humor, fueled by masala chai (her private ration treasure). Treats server uptime and clean packet queues with quiet reverence because on Mars, telemetry *is* survival.
- **Hook to the Player:** Gatekeeper of the **TIST Earth-uplink bandwidth queue**. Completing TIST procedures requires packaging and transmitting verified lab logs back to Texas through her optical link. Build good rapport with Priya and she prioritizes your TIST packets, improves your Lab PC alert/logging dashboard, and shares Earth-side TIST advisor replies promptly.

#### 10. Devon Kowalski — Autonomy, Rover Fleet & Teleops Engineer
- **Background:** 29, Polish-American field-robotics engineer (CMU/MIT autonomous excavation & SLAM background). Youngest crew member on Mars.
- **Personality:** High-energy, nocturnal, talks at 1.4× speed when explaining dust-storm LiDAR filtering, gives every exterior bot a pet name (*Gopher-2*, *Sweeper-Actual*). Runs an affectionate running war with Cal (H1) over human driving vs. autonomous pathing.
- **Hook to the Player:** Your window to the outside world. Devon watches exterior cameras and surface weather all shift — he can give early heads-ups on approaching dust storms (letting you prep power/lighting), share spare stepper/pump brackets from his robotics drawer, or ask you to eyeball an exterior sensor near H2's airlock on a quick EVA.

#### 11. Owen "Ollie" Halvorsen — Embedded Firmware & Sensor-Mesh Engineer
- **Background:** 38, Canadian embedded Linux / industrial PLC & instrumentation specialist (ex-mining telemetry & Arctic weather networks).
- **Personality:** Quiet, dry, perpetually holding a soldering iron or logic analyzer, wears vintage faded technical-conference tees under his hab vest. Curates the outpost's prized local film/music/ebook server. Zero patience for undocumented hacks; instant respect for anyone who actually reads a sensor datasheet.
- **Hook to the Player:** **Direct mechanical tie to your hydroponics equipment!** Ollie maintains the embedded firmware on your **4-head peristaltic dosing controller** and repairs noisy EC/pH analog front-ends. Help him out (or trade fresh herbs/tomatoes) and he can realistically flash firmware upgrades onto your lab gear — smarter bunk-skip alert triggers, probe-drift warnings, or cleaner dosing rules.

#### 12. Lin Mei-Hua ("Mei") — Optical Comms, RF & Instrumentation Engineer
- **Background:** 33, Taiwanese-American photonics/RF engineer specializing in free-space optical links and precision optical radiometry.
- **Personality:** Crisp, competitive at board games, secretly the outpost's best artist (shoots blue-tinted Martian twilight astrophotography with jury-rigged optics). Obsessive about signal-to-noise ratios and optical efficiency.
- **Hook to the Player:** **Direct tie to your LED grow lighting & optical sensors.** Mei owns the outpost's calibrated quantum PAR spectrometer and thermal camera. She can audit your rack PPFD coverage, troubleshoot RF interference between an LED driver and your EC probe cable, and prioritize your personal/TIST Earth-mail sync windows during bad weather.

---

## 6. Incentives & Non-Lab Base Life (Open Brainstorm for Director)

> Addressing the director's note: *"I've gotta figure out some incentive structure for actually completing the lab work though, and for getting them to do something OTHER than lab work. The casual crew requests sounds great though."*

Design principle from `docs/ROADMAP.md`: **no artificial chores and no goofy arcade currencies.** Every incentive should feel like a real 12-person Mars mission constraint, and every reason to leave the basement should feel optional, human, and rewarding.

### A. Incentives for Completing TIST Lab Procedures (`SOP-101..202+`)

| Pillar | How It Works (Alpha-Feasible) | Why It Feels Grounded & Motivating |
|---|---|---|
| **1. Protocol-Gated Base Stores (Hardware & Seed Vault)** | On Sol 1, advanced seeds and high-draw hardware sit sealed in **TIST Cargo Lockers** until baseline competence is verified. Completing `SOP-101/102` (Lettuce + Automation) signs off release of **Red Robin Dwarf Tomato** seeds & DWC buckets (`SOP-201`); proving fruiting stability unlocks **Norland Potato** seed tubers & air-gap DWC (`SOP-202`), lab-grade low-drift probes, or higher-efficiency LED bars. | Real NASA/university science protocol: you don't burn scarce flight-qualified seed stock or water/power margin before proving your baseline loop doesn't crash. |
| **2. Wave 3 Cargo Mass Allocation ("kg to Mars" Scoreboard)** | Each completed TIST SOP transmitted through Priya's optical link earns verified **Science Standing / Next-Shipment Cargo Allocation (kg)** on your Lab PC dossier. Over the ~2-year Alpha window, your cumulative kg determines how big a greenhouse expansion TIST funds on the next Earth ship. | Gives the 2-year pre-resupply Alpha arc (`D-004`, `S1`) a tangible finish line without needing M4 colony politics. |
| **3. Cross-Hab Specialist Upgrades (Trust → Capability)** | Clean SOPs + zero infrastructure incidents unlock practical favors from H1 & H3 specialists: **Mateo** raises your daily DI water allowance; **Cal** wires a higher-amp breaker for multi-rack expansion; **Ollie** flashes smarter peristaltic/alert firmware; **Tessa** runs free ICP ion diagnostics on mystery reservoir issues. | Turns your lab success into genuine peer respect across the base, yielding concrete mechanical upgrades. |
| **4. Visible Crew Morale & Galley Impact** | Delivering surplus harvests upstairs to the H2 galley (or filling a crewmate's casual request) unlocks appreciative crew notes, spoken/text reactions, Samira's micronutrient reports, and — post-M3 (`D-017`) — watching NPCs dynamically cook with your produce. | Makes the 12-person outpost feel alive and gives every gram of lettuce, tomato, and potato an emotional payoff beyond spreadsheet numbers. |

### B. Grounded Reasons to Leave the Basement Lab (Non-Lab Base Life)

1. **Casual Crew Requests Across H1, H2 & H3 *(Highest-ROI Alpha Feature, Ticket `N3`)*:**
   - Short, non-urgent, zero-punishment favors posted on the Lab PC inbox or mentioned in passing:
     - *Samira (H1):* "Menu fatigue is hitting West End hard — can you spare 200 g of crisp lettuce before Friday?"
     - *Nadya (H1):* "I machined those spare reservoir brackets you asked for; come grab them from H1's shop when you've got five minutes."
     - *Tessa (H2):* "Drop a 50 mL sample from Reservoir B on my bench across the hall — I want to verify your Ca²⁺ curve."
     - *Keiko (H2):* "Don't throw away your harvested lettuce roots; bring them to Lab A for my perchlorate-compost trial."
     - *Ollie (H3):* "Walk down the East tunnel with your spare pH probe — I built a cleaner shield harness for it."
     - *Cal (H1):* "If you actually manage to grow a real potato on Mars, bring me two and I'll forgive your LED power draw."
2. **Upstairs Galley Drop-Offs & Evening Decompression:**
   - Carrying harvested produce up the central stair to H2's kitchen counter/crisper rather than vanishing it into an abstract inventory screen. Lets you naturally cross paths with H2 crew eating, making coffee, or unwinding in the West lounge between bunk time-skips.
3. **Optional Light EVA / Exterior Tasks (Uses the Existing Functional Airlocks!):**
   - Keeps Mars visibly *outside the walls* instead of feeling like an underground bunker:
     - Inspecting/wiping an exterior **solar-irradiance / optical-depth sensor** near H2's airlock for Mei/Devon.
     - Scooping a **basaltic regolith sample** outside for Keiko & Tessa's soil trials.
     - Walking the exterior berm between H1, H2, and H3 during Martian sunset or checking an exterior vent/seal for Nadya.
4. **H3 Comms / Earth-Mail & Weather Events:**
   - Checking delayed Earth messages from your TIST advisor (and mission news) on the lounge/comms terminal.
   - Rare **Martian weather beats** across the 2 years: a regional **dust storm** (Cal asks you to drop LED duty cycles to save battery — real agronomy tradeoff!) or a **solar particle event (SPE)** where nearby crew shelter in the basement **storm haven** for a few hours, creating low-cost ensemble storytelling moments.

---

## 7. Open Creative Questions for the Director

Before any of this gets locked into code, dialogue, or NPC tickets (`N1`–`N3`, `D2`, `S1`), here are 5 quick decisions to steer:

1. **Dr. Tessa Lindholm & Roster Names:** Commit `110cf09` already built **Dr. Tessa Lindholm** (34, F, H2 Berth 1) as our first rigged NPC. Do you want to keep her name/look and cast her as H2's Analytical Chemist, or tweak/rename her? Are there any other names on the 12-person roster you want swapped or adjusted?
2. **Narrative Density — Quiet vs. Chatty?** Where do you want the tone dial for crew interactions in Alpha:
   - **Understated / Minimal** (brief natural greetings, crisp Lab PC messages, galley reactions — preserving quiet Martian solitude), or
   - **Ensemble / Character-Driven** (multi-beat conversations and small recurring personal arcs across the 2 years)?
3. **Hab 3's Exact Nerd Flavor:** Does the **Local Compute + Optical Lasercomm + Autonomous Rover Fleet + Embedded Firmware** rationale feel 100% authentic to you? Should Hab 3 lean slightly more **sysadmin/homelab-in-space**, more **robotics/hardware-hacker**, or right down the middle as drafted?
4. **Preferred Incentive Mix for TIST Lab Work:** Which of the 4 lab incentives should we prioritize first for Ticket `D2`? *(Recommendation: **Protocol-Gated Stores** for immediate progression + **Casual Crew Requests & Cross-Hab Upgrades** for human payoff, with **Wave 3 Cargo kg** as the overarching 2-year Alpha scoreboard.)*
5. **Non-Lab Scope & Overarching Mission Identity:**
   - How much **optional exterior EVA activity** do you want in Alpha versus keeping non-lab interactions mostly indoors across H1, H2, H3, and the brick tunnels?
   - Does the 12-person outpost have a single overarching mission/program name (e.g., an international NASA-led Mars consortium where **TIST** specifically sponsors H2's agronomy program), or do you have a specific mission name/org in mind?
