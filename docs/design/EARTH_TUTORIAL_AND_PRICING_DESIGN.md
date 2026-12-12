# Gameplay Design Proposal — Earth TIST Prologue & Player-Set Produce Pricing

> **Status:** Working Gameplay Design Proposal v0.2 — **For Creative Director Review** (`D-006`, aligned with `D-023`)  
> **Scope:** Companion design note to [CREW_AND_OUTPOST_BIBLE.md](file:///C:/Users/Samuel/Documents/Mars/Watney-Protocol/docs/design/CREW_AND_OUTPOST_BIBLE.md).  
> **Tone Anchor (`D-023`):** Meridian Site Services (the commercial site operator) is **capitalist, fiercely competent, generally right about the math, acutely aware of risk and cost optimization, and trying to at least break even** — never a cartoon-villain gouger. Their utility and Earth-food prices reflect real amortized Mars infrastructure and Starship lift costs, and they *rationally want you to succeed*: when you reliably beat Earth lift on `$/kg`, sharing Ship 5 manifest opportunity value improves *their* balance sheet too.  
> **Note on Numbers:** Exact `$/kWh`, `$/L`, `$/kg` Earth-import benchmarks, and Ship 5 mass/volume shadow prices are marked `[ECON]` below so they plug directly into the Space Economics & Outpost Cost Accountant's bottom-up model with zero rewrite.

---

## Why These Two Ideas Are a Massive Leap Forward

1. **The Earth TIST Training Lab** completely eliminates the *"cramped empty room + 28-sol bunk-skip tutorial"* cold-start problem **without sacrificing a single ounce of Mars realism**. The player experiences sowing, probe calibration, scientific-method troubleshooting, and a crisp harvest **inside their first 10 minutes** in a big, sunlit terrestrial lab — then feels the **visceral shock** of stepping into H2's windowless, every-watt-billed Martian basement on Sol 1.
2. **Player-Set Produce Pricing + Ship 5 Opportunity Cost** turns the outpost's commercial `$` economy from a passive utility bill into a **juicy, human strategy lever**. You aren't just trying to stay solvent — you're balancing crew goodwill, peer favors, profit margin, crop quality, and **freeing up priceless mass & fairing volume on Starship 5 (2039)** so both you and the site operator come out ahead.

---

## Part I: The Earth Pre-Deployment Training Lab ("Big Damn TIST Lab")

### 1. Setting & Sensory Contrast (The Emotional Setup)
- **Location:** Texas Institute for Science and Technology (TIST) — Controlled-Environment Agriculture (CEA) High-Bay Training Greenhouse (bright natural daylight, blue Earth sky, green horizon outside high glazing, spacious concrete aisles, loud cheerful fans, cheap municipal water & `$0.12/kWh` grid power).
- **The Mentor:** One grounded, pragmatic **TIST Senior CEA Instructor** (e.g., *Dr. Morales* or *Coach/Prof. Harrell* — director's pick) who walks station-to-station with you in a crisp 10–15 minute pre-deployment checkout before your crew boards **Ship 4**.
- **The Cut to Mars (The "Subnautica" Moment):** You finish your Earth certification, listen to the deployment briefing (*"On Earth a liter of water is basically free and power is twelve cents. On Mars, Meridian had to launch, land, and bury three fission reactors just to keep the lights on — so every watt and every liter carries real amortized cost..."*), step through the transition — and suddenly you are standing in **H2's 20 m² subterranean lavacrete basement**, red Arcadia Planitia dust outside the upper porthole, flat-packed gear, and your first real Mars utility meter ticking. **The contrast teaches Mars better than ten pages of lore.**

### 2. The 12-Minute Hands-On Prologue Flow (Zero Bunk-Skip Waiting!)
Because Earth's TIST lab is an active university facility with **already-running demo benches at every crop lifecycle stage**, the player learns every core mechanic *hands-on* without ever hitting `+7 Sols`:

| Station | Pre-Staged Hardware (100% Existing Assets!) | What the Player Physically Does (~2 min each) | Real Lesson Learned |
|---|---|---|---|
| **1. Propagation & Lifecycle Walk** | Mini-DWC Germination Tray (Day 3 white roots) + 2-Tier NFT Rack (Tier 1: Day 14 rosette, Tier 2: Day 28 harvestable butterhead) | Inspect rooted rockwool plugs, transplant 2 seedlings into open NFT sites, snip & weigh a mature Day-28 butterhead head on the bench scale. | Instant tactile harvest win in minute 3; visual lifecycle literacy (seedling → rosette → heading → mature). |
| **2. Chemistry & Mixing Bench** | Fresh 20 L Sump + 10 L Carboy + Prep Bench Jugs (`Part A`, `Part B`, `pH-Down`, `pH-Up`) | Fill sump from tap, dose `Part A` → circulate → dose `Part B` (instructor warns why mixing concentrates causes milky `CaSO₄` fallout), dip handheld probe, titrate `0.4M HNO₃` to pH `5.8`. | Physical carboy/dosing muscle memory + carbonate buffering & mixing order. |
| **3. Scientific Method & Diagnosis Bay** *(The Hook!)* | **Sabotaged "Exam Bench"** — 1 sick NFT lettuce rack (pale yellow inner leaves, probe reading `pH 5.9` on a drifted handheld probe!) + 1 Air-Gap Potato DWC bucket with waterline accidentally filled above the `14 L` amber rim. | Instructor doesn't tell you the answer — they walk you through the **Scientific Method**:<br>1. **Observe** symptoms (yellow young leaves; swollen white bumps on submerged potato).<br>2. **Verify Instrument** against Prep Bench buffers (`7.00 / 4.01 / 1.413`) → discover the probe drifted `-0.8 pH` (true pH is `6.7` → Fe-EDTA lockout!).<br>3. **Hypothesize & Intervene** (calibrate probe, titrate pH down; drain potato bucket below `14 L` rim).<br>4. **Confirm** via Lab PC Notebook / Multi-Ion Photometer. | Teaches Watney Protocol's signature **No-Magic Detective Play** before Mars stakes go live! |
| **4. Fruiting & Automation Bay** | Aerated 20 L DWC Red Robin Tomato (visible yellow blossoms + red cherry trusses) + mounted **4-Head Peristaltic Controller** + **Steam Autoclave**. | Pick a ripe cherry tomato truss, inspect the staggered 4-head dosing rule table (`Part B` delayed ≥ 5 min after `Part A`), and load used rockwool plugs into the autoclave. | Previews Act I–II progression (DWC fruiting, automation, plug recycling) so the player *craves* earning them on Mars. |
| **5. Pre-Deployment Briefing Desk** | Wall map of **Arcadia Planitia** + **Ship 4 / Ship 5** Starships + TIST 24" Lab PC. | Instructor gives the brisk 90-second Mars rundown: Wave 1's four builders in H1, your 8-person Wave 2 cohort across H2/H3, Meridian Site Services' break-even utility & commissary math, the 26-month synodic clock until Ship 5, and TIST's 2-year feasibility mandate. Click **"Board Ship 4 — Depart for Mars"**. | Grounds the whole game's story, economy, and stakes cleanly before Sol 1. |

### 3. Alpha Scope Discipline (Fast & Buildable!)
- **Zero New Core Sim Systems Required:** Reuses `HydroSim`, `HydroMeshFactory`, `HydroHud`, racks, DWC buckets, germination baths, Ion Photometer, Autoclave, and Sticky Notes 1:1.
- **One Single Scene (`earth_tist_lab.tscn`):** One bright open-plan glass-walled greenhouse bay (`~18 m × 12 m`) with a clean blue Earth skybox, simple sunlit exterior ground/trees plane, pre-seeded demo hardware, and **1 TIST Instructor NPC** (using our existing `N1` NPC rig pipeline + concise station-by-station dialogue/prompts).
- **Mandatory Quality-of-Life:** Main Menu / New Game offers both **"Start Pre-Deployment Training (Earth — Recommended)"** and **"Skip Straight to Mars Arrival (Sol 1)"** so playtesters and returning players never feel trapped.
- **Payoff on Mars Sol 1:** Because Earth already taught the basics, `TIST-SOP-101..202` on Mars shift from *"how to click buttons"* into **real Martian commissioning milestones** that pay TIST grant tranches while you stand up your cramped basement operation from scratch!

---

## Part II: Player-Set Produce Pricing & Martian Cost Accounting

### 1. Where the Player Interacts With Pricing (Diegetic + Clean)
- **Lab PC → `Market & Pricing` Tab:** Your commercial control board — updated live from metered lab utilities and actual weighed harvests.
- **Physical Basement / Galley Price Slate:** A small chalk/e-ink board beside your H2 bench scale (and mirrored in H2's upstairs galley) showing today's fresh inventory and your posted `$/kg` prices so crew reactions feel rooted in the physical space.

### 2. The Three Numbers That Make Pricing Instantly Understandable
For each active crop (`Waldmann's Green Lettuce`, `Red Robin Dwarf Tomato`, `Norland Potato`, plus Act II deep-vault greens), the Pricing Terminal displays **three clean, honest benchmarks** (populated by our Space Economics model `[ECON]`):

```text
WALDMANN'S GREEN LETTUCE (Fresh Butterhead · Grade A)
├── Your True Unit COGS:          $[ECON]/kg   (Power + Water + Plugs + Salts + Lease)
├── Meridian Earth-Import Cost:   $[ECON]/kg   (Starship Mass Lift + Fairing Volume + Storage Overhead)
└── YOUR ASKING PRICE:        ◄── $[SLIDER]/kg ──►   (Margin: +$X/kg | Est. Demand: High)
```

- **Why Showing Both Mass & Volume Cost Matters:** Hovering the Meridian Earth-Import Cost shows a crisp, transparent break-even breakdown (zero arbitrary villain markup — Meridian simply passes through the real math of flying groceries to Mars):
  - *Landed Mass Freight (`$/kg`)* — real amortized Starship surface delivery cost.
  - *Pressurized Volume & Packaging Penalty* — lightweight bulky items (freeze-dried greens, retort pouches, hydration packaging) consume disproportionate pressurized Starship fairing volume, driving real equivalent Earth-food cost even higher!
- **Why Showing Live True Unit COGS Is Addictive:** Every time you lock in fixed-height stacked LEDs (cutting lease/kg), flash Ollie's phase-aware controller (stopping reservoir dumps), or swap `$40` Earth rockwool for Kwame's `$2` spun Martian basalt wool, you literally **watch your Unit COGS bar drop in real time** — giving you the freedom to either **cut prices to win over the base** or **pocket bigger margins to fund your next expansion**!

### 3. Four Meaningful Pricing Bands (No Right Answer — Pure Strategy)

| Player Price Band (% of Meridian Import Price) | Crew & Sponsor Demand | Hab Goodwill & Specialist Perks | Cash Flow & Strategic Role |
|---|---|---|---|
| **1. Below COGS ("Loss Leader")** | Instant sell-out; every crew member grabs some. | **Rapid Goodwill Surge** — great way to hook H1's skeptical builders with their first crisp greens in 2 years! | Bleeds cash per kg; sustainable only for 1–2 promotional harvests. |
| **2. Crew-Friendly (~35%–55% of Import)** | **Booming demand** — all 11 crew + Samira's medical wellness fund + H1/H3 standing weekly orders. | **High Goodwill + Reciprocal Favors:** Nadya discounts custom rack brackets, Ollie prioritizes your firmware board, Kwame/Tessa run cheaper/faster assays, Cal shares favorable power-scheduling windows. | Steady, safe income; rewards crushing your COGS so you stay profitable even at friendly prices. |
| **3. Commercial Sweet Spot (~55%–75% of Import)** | **Healthy steady demand** from sponsors and regular buyers; picky about produce quality. | **Neutral / Respectful Business:** Crew and Meridian both respect clean economics — you're clearly beating Earth lift while running a disciplined lab; contractors bill standard published rates. | **Fastest healthy capital build** for buying extra DWC tubs, 4-head dosers, and Era 2 Ag Annex savings. |
| **4. Overpriced / Near-Import (~80%–100%+ of Import)** | **Demand collapses** — crew buys only tiny craving amounts or sticks with Meridian's shelf-stable commissary stock. | **Rational Pushback!** Crew balks at paying near-freight prices for local greens (*"If it costs what Earth lift costs, why am I paying you?"*), standing orders cancel, and **Cal/Mateo/Nadya stick strictly to standard billable shop rates** (no off-the-clock favors). | High per-kg margin only during acute cravings/shortages, at real social & operating-cost risk. |

### 4. Connecting Real Agronomy Science Straight to Price (Produce Grading)
Real `HydroSim` physiology feeds directly into sale quality — zero fake RNG:
- **Grade A (Crisp / Unblemished):** Sells at **100% of your posted price** + boosts Goodwill.
- **Grade B (Minor Ca Tipburn / Mild BER / Slightly Bolted):** Auto-flagged on the bench scale; buyers expect a **25–35% markdown** ("Galley Seconds") or pass if you're pricing aggressively. Fixes your VPD/Ca/pH = instant raise!
- **Grade C (Soft Rot / Severe Lockout / Dead):** Unsellable as human food — route to **Keiko's Lab A compost/bio-recovery bin** for partial salt/nutrient credit instead of a total loss.

### 5. Ship 5 Manifest Opportunity Cost — The Macro Game Hook!
Under `D-022`, Mars gets **strictly 1 Starship (`100 t` cap) per 26-month window** (`Ship 5` arrives ~Sol 760). Every kilogram of food Earth doesn't have to pack onto Ship 5 frees **mass AND pressurized fairing volume** for high-value hardware (extra ROSA solar wings, drill heads, reactor spares, science instruments, or extra settler berths).

How the player *feels* and *plays* this on the Lab PC:
- **Ship 5 Manifest Displacement Tracker:** Tracks your **verified sustainable Martian food output** (rolling 60-sol proven kg/sol — so you must prove *reliable* production, not one lucky crop) and converts it into:
  - **Earth Food Mass Displaced (`kg`)**
  - **Pressurized Fairing Volume Freed (`m³`)**
  - **Estimated Ship 5 Opportunity Value Unlocked (`$[ECON]`)**
- **Tiered Manifest Rebates & Slot Credits (Aligned Commercial Incentives):** Meridian isn't your adversary — they're a razor-sharp operator trying to break even on a multi-billion-dollar Mars outpost. Every ton of bulky Earth food you reliably displace lets Meridian & TIST fly higher-revenue hardware and additional paying berths on Ship 5, directly improving *their* balance sheet. So once you prove sustained reliability (rolling 60-sol track record), Meridian rationally shares that Ship 5 opportunity value with you:
  - **Milestone 1 — Proof of Concept (`~150 kg` verified displaced):** TIST & Meridian Manifest Rebate cash bonus + unlocks requisition of specialty deep-vault seeds / precision instruments.
  - **Milestone 2 — Approved Local Supplier (`~500 kg` verified displaced):** Meridian signs you as an approved local food vendor — reducing your basement lease overhead and co-financing/greenlighting **Nadya's crew** to print your **Era 2 Pressurized Ag Annex** off H2 because local calories make Wave 3 profitable!
  - **Milestone 3 — Beating Earth Lift (`~1,200+ kg` verified displaced · Alpha Finale):** Over a metric ton of food displaced from Ship 5's manifest — directly enabling Meridian to fly extra paying commercial workers, industrial hardware, and Wave 3 settlers (all eager customers for your annex!).

---

## 3 Sharp Questions for the Creative Director

1. **Earth Instructor & Tone:** Who do you picture running the **Big Damn TIST Earth Lab**? A warm, sharp veteran professor (*"Dr. Harrell"*, decades of NASA/university CEA research, slightly envious you're the one actually flying to Mars), or a brisk no-nonsense TIST flight-readiness lead?
2. **Pricing Granularity:** Should the player set **one clean `$/kg` price per crop** (Lettuce, Tomato, Potato — 3 sliders total, super scannable and fun to tweak) plus optional **Standing Weekly Contracts** with specific habs/sponsors (e.g., *"H1 Builders Weekly Salad & Tomato Crate — locked 10% volume discount"*), OR would you want separate pricing per individual buyer?
3. **Earth Lab Timing & Replayability:** Do you envision the Earth TIST Lab as a crisp **10–15 minute guided prologue** (tight, memorable, zero slog) before the dramatic cut to Mars Sol 1 — with a **"Sandbox / Refresher"** option from the main menu if someone ever wants to test a crop or experiment with cheap Earth utilities without risking their Mars bank account?
