# Stage 1 Architectural Draft — Hab 1 West Common Room ("The Pioneer Lounge")

> **Status:** **Stage 1 Director Proposal** (`docs/AGENT_GUIDE.md`, `D-006`)  
> **Scope:** Design Draft ONLY — zero `.gd` script edits and zero `MANIFEST.csv` edits until Director sign-off.  
> **Grounded Against:** `site_builder.gd` (L1560–1960, L3878–3963), `hab1_crew_routines.gd` (L420–459, L660–675, L919–985), `test_hab_switches_airlock_lounge.gd` (L321–371), `CREW_AND_OUTPOST_BIBLE.md` (v0.7), and `docs/MANIFEST.csv` (`D-030` baseline: Ship 3 = `85,251.5 kg` / `14,748.5 kg` free).

---

## 1. Diagnosis — Why Hab 1's West Half Feels Empty Right Now

Removing the upstairs common-area teleops station (`H1-TEL-01`, `D-030`) exposed the true scale of Hab 1's West Common Room (`x ∈ [-11.00 .. -4.40 m]`, `z ∈ [+0.45 .. +5.50 m]` in local H1 coordinates, world `x = -30.0 + lx`): **`6.60 m × 5.05 m = 33.3 m²`**.

Right now, **~19 m² (~57%!) of that room is bare dead floor**:
1. **Dead Void #1 (Entire SW Quadrant, `11.2 m²`):** `x ∈ [-11.00 .. -4.60], z ∈ [+0.45 .. +2.20]` — a completely blank `6.40 m` interior South wall (`B2_N`, backing Cal's Berth) staring at the exposed back of a small `1.88 m` TV stand stranded in mid-room at `z = +2.41`.
2. **Dead Void #2 (Center-North Gap, `8.0 m²`):** `x ∈ [-7.10 .. -4.30], z ∈ [+2.60 .. +5.45]` — a wide empty pocket between the NW sofa arm (`x = -7.20`) and the West EVA Suit Lockers (`x = -4.25`).
3. **Seating Bottleneck:** Even though Hab 1 is the **Wave 1 Meridian Pioneer Hub** where all 12 outpost crew gather for movie nights, board games, and acoustic guitar jams, the NW couch currently fits only 2–3 people comfortably.

**The Fix:** Divide the `33.3 m²` West half into **three cohesive, open-sightline pioneer zones** anchored around a double-sided low media divider — eliminating both dead voids while keeping **generous `1.05–1.45 m` circulation lanes** to the EVA Lockers, West Berth Corridor (`HALL_W`), Airlock Pad, and Stairwell!

---

## 2. Exact To-Scale ASCII Floorplan (Hab 1 Local Coordinates; World `x = -30.0 + lx`)

```text
  z (North +Z — SHELL_N inner face = +5.50 m)
  +5.50 +-----------------------------------------------------------------------+------------------+
        |  [NW L-SECTIONAL SOFA — North Run x=-10.06..-7.20, z=4.57..5.41]      |  WEST EVA SUIT   |
        |  +-------------------------------+         +------------+             |  & BOOT LOCKERS  |
        |  |   (lounge_tv_1) (lounge_tv_2) |         |  CHAIR A   |  1.20 m     |  x=-4.25..-2.45  |
  +4.60 |  +-------+-----------------------+         | (-6.15,    |  clear      |  z=4.96..5.48    |
        |  | WEST  |      WOVEN RUG 4.8x2.9m         |  +4.72)    |  walkway    |  [Donning Bench] |
        |  |CHAISE |   +-----------------+           +-----+------+  to EVA     |     z=4.72       |
  +3.90 |  |(read) |   |  COFFEE TABLE   |                 | (O) Side Table     +------------------+
        |  |       |   | (-8.55, +3.80)  |         +-------+------+  (-5.60,+4.10)        |
        |  +-------+   +-----------------+         |  CHAIR B /   |                       |
  +3.20 |  x=-10.91..-10.05                        |  JAM CHAIR   |   (lounge_entry       | AIRLOCK
        |  +-----+   [0.72 m pass-through]  [Gtr]  | (-6.05,+3.42)|    -6.80,+3.30)       | PAD ->
        |  |SHARED|                         (-6.85 +--------------+                       | x=-2.25
  +2.60 |  |LIBR. |  +=========================+  +2.85)                                  |
        |  |BOOK- |  | DOUBLE-SIDED WALNUT TV  |         OPEN COMMON FOYER                |
        |  |CASE  |  | CREDENZA & SLAT DIVIDER |         (corridor_w_mid                  |
        |  |1.20m |  | x=-9.85..-7.35, z=+2.58 |          -3.40, +2.50)                   |
  +2.00 |  +-----+   +=========================+                                          |
        |  |     |     [Chr N1]     [Chr N2]                                              |
        |  |COFF.|  1.30m +------------------+  [Chr E]                                   |
  +1.40 |  |& TEA|  lane  |  WALNUT GAME &   |  (-7.00,                                   | [STAIR
        |  | BAR |        |  BRIEFING TABLE  |   +1.42)       2.10 m open foyer           |  TOP]
        |  |+PIN-|        | (-8.15, +1.42)   |                into HALL_W & Stair         | -1.45,
        |  |BOARD|        |  1.60 x 0.84 m   |                                            | +1.35
  +0.80 |  |&CURIO        +------------------+                                            |
        |  |SHELF|        | SOUTH BANQUETTE  |             +------------------+           |
  +0.45 |  +-----+--------+------------------+-------------+ HI-RISE MAP &    +-----------+
        +------------------ B2_N SOLID WALL (z=+0.45) -----+ DROP-ZONE CONSOLE+  HALL_W MOUTH
        x=-11.00         x=-9.60           x=-7.15       x=-6.25           x=-4.75  x=-4.60..-2.15
        (SHELL_W)                                                                 (Berths 1 & 2)
```

---

## 3. Zone-by-Zone Design Breakdown (Tailored to Hab 1's 4 Pioneers)

### Zone 1 (NW & Center-North) — Expanded Pioneer Media & Acoustic Lounge
*Footprint: `x ∈ [-10.92 .. -5.45]`, `z ∈ [+2.40 .. +5.44]` — **Seats 6–7 crew comfortably!***

- **Existing L-Sectional Sofa (Anchored in NW Corner):** Keeps its exact snug wall clearances (`7.5 cm` off `SHELL_W`, `6.5 cm` off `SHELL_N`) and preserves `lounge_tv_1` `(-9.20, +4.95)`, `lounge_tv_2` `(-8.00, +4.95)`, and `lounge_read` `(-10.45, +4.20)` identically!
- **Expanded Woven Wool Area Rug (`4.80 m × 2.90 m`, centered `(-8.30, +4.00)`):** Replaces the cramped `3.90 × 2.35 m` rug so the sofa, coffee table, and new accent chairs read as one grounded, warm pioneer gathering island.
- **2× Lightweight Anodized-Aluminum & Linen Accent Lounge Chairs + Round Side Table (Fills Dead Void #2!):**
  - **Chair A (`(-6.15, +4.72)`, angled `-35°` SW):** Positioned `1.05 m` east of the sofa arm and `1.55 m` west of the EVA Lockers (`x = -4.25`), preserving a crisp **`1.20 m` clear aisle** to the mudroom donning bench.
  - **Chair B / Mateo's Jam Chair (`(-6.05, +3.42)`, angled `-75°` W/SW):** Armless low-sling anodized frame specifically shaped so **Mateo Delgado** can sit comfortably with his carryable travel acoustic guitar (`H1-LNG-01`, `2.2 kg`), paired with a compact **low footstool** and his **A-frame guitar stand** at `(-6.85, +2.85)`!
  - **Round Walnut/Steel Side Table (`(-5.60, +4.10)`, `Ø 0.48 m`):** Holds Cal's insulated steel thermos, ceramic mugs, and a warm low-glare reading lamp (`0` extra OmniLight3Ds if emissive shade, or tied into existing common zone).
- **Double-Sided Walnut Media Credenza & Slatted Acoustic Divider (`x ∈ [-9.85 .. -7.35], z = +2.58`, `2.50 m × 0.36 m`):**
  - Replaces the exposed-back floating TV box (`z = 2.41`) and shifts `+17 cm` North (ideal `2.41 m` viewing distance for the `1.68 m` display, while expanding the SW nook behind it to `1.95 m` clear depth!).
  - Features a **`1.15 m`-tall vertical walnut-slat backing screen** behind the TV posts (hides cables cleanly from the SW Game Nook while keeping full upper vaulted-ceiling sightlines open!), with **north-facing cubbies** (media remotes, wireless headsets, Ollie's NVMe movie-archive link box) and **south-facing cubbies** (board-game fabric pouches, playing cards, chess clock, poker chips).

---

### Zone 2 (SW — Reclaimed Old Teleops Corner) — Multi-Hab Card, Chess & Briefing Nook
*Footprint: `x ∈ [-9.20 .. -6.70]`, `z ∈ [+0.48 .. +2.25]` — **Fills Dead Void #1 with zero cramped aisles!***

- **Built-In South-Wall Pioneer Banquette (`x ∈ [-9.15 .. -7.15]`, `z ∈ [+0.48 .. +1.00]`):**
  - Bolted flush against the solid `B2_N` wall (`z = +0.45`) with warm burnt-rust/charcoal wipeable wool-blend cushions (matching H1's palette) and **3 deep under-seat stowage drawers** (board games, spare EVA gloves, dry snacks). Using a banquette on the South wall eliminates chair-pullout waste, letting the nook fit comfortably inside `1.95 m` depth!
- **Walnut Game & Crew Briefing Table (`1.60 m × 0.84 m`, centered `(-8.15, +1.42)`, `h = 0.74 m`):**
  - Seats **5–6 crew** (2–3 on the banquette + **2 lightweight bent-Al/felt card chairs** on the North side at `(-8.55, +2.04)` and `(-7.75, +2.04)` + **1 end chair** on the East at `(-7.00, +1.42)`).
  - *Visual Storytelling Props:* Pre-dressed with a crisp deck of cards + scattered hands on one side (ready for H1's `CARDS >= 2` social routine!) and a felt coaster tray — plus room for **Elena Reyes's** Euro strategy games or **Kwame Mensah's** carryable magnetic chess set on cross-hab game nights!
  - *Lighting:* A single slim suspended warm-white (`3000 K`) linear/pendant fixture centered over the tabletop (`(-8.15, y = 2.15, +1.42)`), giving the SW corner an unmistakable cozy pub/field-station pool of light.

---

### Zone 3 (West Wall Spine + SE Hallway Anchor) — Shared Library, Coffee Bar, Pioneer Pinboard & Arcadia Map
*Footprint: West Wall `x ∈ [-10.95 .. -10.48], z ∈ [+0.62 .. +3.08]` + SE Wall `x ∈ [-6.25 .. -4.75], z ∈ [+0.47 .. +0.83]`*

1. **Shared Outpost Library Bookcase (`x = -10.76, z = +2.48`, `1.20 m W × 0.38 m D × 1.95 m H`):**
   - Solves a real `D-030` continuity need! Now that individual crew berths were trimmed to a single compact shelf (`290 kg/berth`), this wall unit physically houses Hab 1's **shared curated hardcover classics & technical manuals (`H1-BOOK-01`, `28` vols)** plus a bottom shelf of rolled `H4–H6` structural prints and binders.
2. **Insulated Coffee, Tea & Hydration Credenza Bar (`x = -10.72, z = +1.22`, `1.20 m W × 0.46 m D × 0.86 m H`):**
   - Gives the West half its own grab-and-go warm-beverage station (especially realistic for crew waiting on the West Hygiene Pod `HYG W` in the morning or playing late-night cards!) — twin brushed-steel insulated pump carafes (coffee + hot water), **Dr. Samira's** airtight mint-tea tin, a PEEK-printed mug tree (`0 kg` Earth), and an anodized biscuit/ration-bar tin. Leaves a generous **`1.30 m` standing lane** (`x = -10.49 .. -9.19`) in front of the Game Nook!
3. **Meridian Pioneer Pinboard & Basalt/Brick Curio Shelf (Mounted above Coffee Bar at `x = -10.96, y = 1.12..2.05, z = +0.68..+1.76`):**
   - **Cork/Magnetic Mission Pinboard:** Wave 1 landing & lavacrete-printing polaroids, Meridian & McMurdo/North Sea patches, H1 Fold-Away Gym signup sheet, and a laminated **`H4–H6` Weekly Pour & Cure Checklist** (complements the digital countdown board over the East dining table!).
   - **Floating Sintered-Brick Curio Ledge (`0 kg` Earth!):** Displays **3 local Arcadia basalt hand specimens**, **Nadya's first fired Martian sintered brick** stamped `"SOL -680 · H1"`, and a cut cross-section of a lavacrete wall bead.
4. **SE Foyer Anchor — Framed Arcadia HiRISE Map & Drop-Zone Console (`x = -5.50, z = +0.47..+0.83`, `1.50 m W`):**
   - Terminates the blank South wall right beside the West Berth Hallway mouth (`x = -4.60`, `15 cm` clean setback from the bullnose corner!).
   - **Wall-Mounted Framed NASA MRO HiRISE Arcadia Planitia Topographic Map (`1.35 × 0.85 m`)** with colored pushpins marking `Block 1`, `Block 2`, `FSP Farm`, `Rodwell`, `Sabatier Pad`, and `Bullseye Ice Crater`.
   - **Slim `0.34 m`-deep Drop-Zone Console** below it with an EVA handheld-radio charging cradle, crew datapad dock, and salvaged lander-aluminum key/dosimeter catch-all tray (`0 kg` Earth).

---

## 4. NPC Routine & Automated Test Integration (`hab1_crew_routines.gd`)

1. **Dedicated H1 Card-Night Waypoints (Zero Conflict with East Dining Table!):**
   - Currently `hab1_crew_routines.gd` routes H1's `Playing Cards` (`CARDS >= 2` social rule) to `galley_seat_0..3` on the East dining table.
   - Adding **`h1_game_seat_0..3`** around the new SW Game Nook (`(-8.55, +0.96)`, `(-7.75, +0.96)`, `(-8.55, +2.06)`, `(-7.75, +2.06)` + `h1_game_entry` at `(-6.30, +1.65)` linked cleanly to `corridor_w_mid` & `lounge_entry`) moves evening card nights into the dedicated SW nook — leaving the East dining table for meals!
2. **Mateo's Acoustic Guitar & Lounge Chair Waypoints:**
   - Add **`lounge_jam`** at Chair B `(-6.05, +3.42)` and **`lounge_chair_a`** at Chair A `(-6.15, +4.72)` so when Mateo carries his guitar out to the H1 Lounge (`_select_carried_prop` L426), he heads straight to the jam chair beside his wire guitar stand (`(-6.85, +2.85)`), and up to 4 crew can spread naturally across the sectional + accent chairs during TV/Movie nights!
3. **Morning Coffee Wait (`Morning Coffee (HYG Full)`):**
   - Crew coming out of `H1 B1/B2` (`Nadya`, `Cal`) when `HYG W` is busy can grab coffee right at **`h1_west_coffee`** `(-9.95, +1.22)` instead of walking all the way across the hab to the East galley!
4. **Proactive Automated Test Note (`test_hab_switches_airlock_lounge.gd` L348–371):**
   - That legacy test currently asserts `max_east_x <= -7.05` inside `lx < -5.50 and lz > 2.60 and lz < 5.49` across H1, H2, and H3. When Zone 1's Accent Chairs (`x ≈ -6.15`) are built in H1, we should cleanly update the H1 branch of that assertion to `<= -5.30` (preserving the strict `>= 1.05 m` EVA-locker walkway check!) while keeping H2/H3 at `<= -7.05` unless mirrored later.

---

## 5. Starship Mass Budget Preview (`docs/MANIFEST.csv` — Ship 3)

All new items use flight-realistic anodized aluminum, honeycomb-core walnut veneer, and lightweight woven textiles — **zero heavy Earth cast iron**:

| Proposed Item / Upgrade (`H1-LNG-01` Expansion, Ship 3) | Mass Delta (`kg`) | Origin | Notes |
|---|---:|:---:|---|
| 2× Anodized-Al & Linen Accent Lounge Chairs (`2×14 kg`) + Side Table (`8 kg`) + Jam Footstool (`4 kg`) | `+40.0` | Earth | Seats 2–3 extra crew in Center-North Zone 1 |
| Expanded Woven Wool Area Rug (`3.90×2.35 → 4.80×2.90 m` delta) | `+8.0` | Earth | Grounds full Zone 1 seating group |
| Double-Sided Walnut Media Credenza & Vertical Slat Divider (`2.50 m`) | `+55.0` | Earth | Replaces exposed-back TV box; dual-sided storage |
| SW Game Nook: Built-In Banquette w/ Drawers (`48 kg`), `1.60×0.84 m` Table (`28 kg`), `3×` Card Chairs (`19.5 kg`), Pendant (`2.5 kg`) | `+98.0` | Earth | Fills old teleops corner; dedicated Cards/Chess hub |
| West Wall Spine: Shared `1.20 m` Library Bookcase (`32 kg`), Coffee/Tea Credenza + Carafes (`42 kg`), Pinboard (`6 kg`) | `+80.0` | Earth | Houses consolidated `D-030` shared books (`H1-BOOK-01`) |
| SE Foyer: Framed Arcadia HiRISE Map + Slim Drop-Zone Console + Radio Charger | `+24.0` | Earth | Anchors South wall beside `HALL_W` mouth |
| Sintered-Brick Curio Ledge, Basalt Cobbles, Nozzle Coupon, PEEK Mug Tree, Lander-Al Catch-All Tray | **`0.0`** | **ISRU** | Local Martian material & `H1-FAB-01` shop offcuts |
| **TOTAL SHIP 3 MASS DELTA** | **`+305.0 kg`** | **Earth** | **Ship 3: `85,251.5 → 85,556.5 kg` (`85.6%`, `14.44 t` free!)** |

> **Net Living-Deck Mass Sanity Check:** Removing `H1-TEL-01` (`-215 kg`) and trimming `H1-BRT-01` + `H1-BOOK-01` (`-352 kg`) under `D-030` saved **`-567 kg`** on Hab 1's Living Deck — so adding this entire 3-zone Pioneer Lounge still leaves Hab 1 **`-262 kg` LIGHTER** than before `D-030`!

---

## 6. Quick Director Decisions (Approve or Tweak in 30 Seconds!)

1. **SW Corner Identity (Reclaimed Teleops Bay):** Lock **Option A — Multi-Hab Card, Chess & Tabletop Nook** (banquette + `1.60×0.84 m` game table + pendant, hooked straight into `hab1_crew_routines.gd`'s `CARDS >= 2` social rule) — OR would you prefer **Option B — Pioneer Map & Project Drafting Table** (high standing/stool table covered in rolled `H4–H6` blueprints & scale brick models, keeping Cards on the East dining table)?
2. **TV & Divider Layout:** Approve the **Double-Sided Low Walnut Media Credenza + Vertical Slatted Divider (`z = +2.58`)** splitting Zone 1 and Zone 2 back-to-back with open upper sightlines — OR would you rather mount the TV flush on the **West Wall (`SHELL_W`)** and rotate the L-sectional to face West?
3. **Future H2 / H3 Consistency:** Keep this rich 3-zone Pioneer Lounge **exclusive to Hab 1** (making H1 the outpost's warm founding clubhouse/pub since H2 & H3 still keep their upstairs teleops consoles), OR also mirror a lighter **Shared Library Bookcase + Arcadia HiRISE Map** onto H2 & H3's blank South-East wall (`x = -6.25..-4.75`) later?
