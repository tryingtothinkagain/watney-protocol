# Stage 1 Design Proposal — Revised Hab 1 Layout & 2-Year Wave 2 Block (H4–H6) Construction Plan

> **Status:** **Stage 1 Proposal — Awaiting Director Approval Gate #1** (`docs/AGENT_GUIDE.md`, `D-006`)  
> **Scope:** Proposal ONLY — zero code, scene, mesh, or `MANIFEST.csv` edits until Gate #1 signoff.  
> **Grounded Against:** `game/scripts/site/site_builder.gd`, `game/scripts/site/mars_surface_infra_builder.gd`, `game/scripts/site/mars_landscape_builder.gd`, `game/assets/terrain/arcadia_hirise_meta.json`, `docs/MANIFEST.csv`, and `docs/design/CREW_AND_OUTPOST_BIBLE.md`.

---

## Executive Intent

Hab 1 (`x = -30 m`, West End) is home to the **four Wave 1 Site Contractor pioneers** (*Nadya Koroleva*, *Callum "Cal" MacLeod*, *Mateo Delgado*, and *Dr. Samira Al-Mansoor*) who arrived on **Ship 3 (2035)**, built H1–H3, and now spend the ~2-year Alpha window (**Sol 1 `2037-12-17` → Ship 5 `2040-05-22` [Sol 864]**) actively printing and outfitting **Block 2 (Hab 4, Hab 5, Hab 6)** so the next wave of settlers has pressurized homes ready upon touchdown.

This proposal covers two tightly linked pillars:
1. **Section A — Revised Hab 1 Interior Layout:** Re-partitioning and outfitting Hab 1 *inside its exact existing `22.0 m × 10.6 m` lavacrete shell* (`site_builder.gd`) so every room reflects its 4 specific crew members — anchored by a dedicated **Basement Teleoperations & Construction Command Bay** right off the H1↔H2 tunnel!
2. **Section B — Programmatic 2-Year Wave 2 Construction Plan (`H4–H6`):** A deterministic, **arbitrary-speed-safe** `ConstructionSim` driving live 3D-printed lavacrete walls, autonomous hauler refills, and Hab 1 teleop operator schedules that works identically at `1×` real-time, `60×` Sky Watch, or `+30 Sol` bunk skips.

---

## Section A — Revised Hab 1 Layout (Tailored to Its 4 Characters)

### 1. Zero-Shell-Rework Constraint (`site_builder.gd` Exact Fit)
Currently, `site_builder.gd` builds Hab 1 (`H1`, world origin `x = -30.0, z = 0.0`) as an identical clone of Hab 2's shell and partitions:
- **Clear Interior Shell:** Local `x ∈ [-11.0, +11.0]` (`22.0 m` E–W) × `z ∈ [-5.1, +5.5]` (`10.6 m` S–N) = **`233.2 m²` per deck**.
- **Unchanged Structural Geometry:** Same outer 3D-printed lavacrete shell, same vaulted roof, same `0.34 m` inter-floor deck, same central E–W steel stairwell (`STAIR_Z = +1.35`), same `+Z` North prefab titanium EVA airlock (`x ∈ [-2.25, +2.25], z ∈ [+4.8, +5.5]`), same NW `SHL S-01` Storm Haven, and same East basement bulkhead hatch (`x = +11.0, z = 0.0`) into `Tunnel_H1_H2`.
- **Only One Partition Change Needed:** In H1's basement South row (`z ∈ [-5.1, -0.8]`), **omit the single interior divider wall at `x = +5.575`** (merging Bays `B-03` + `B-04` into one dramatic `10.85 m × 4.3 m` **Teleoperations & Construction Command Bay**!) and upgrade `MED M-01`'s sliding door into a positive-pressure dust-isolated glass/titanium medical seal. Everything else is pure interior prop/station outfitting!

---

### 2. Hab 1 Basement Floorplan (Local `x ∈ [-11.0, +11.0]`, `z ∈ [-5.1, +5.5]`)

```text
                             NORTH (+Z = +5.5 m) — Exterior Airlock Overhead
      x=-11.0       x=-6.7        x=-2.4        x=0.0          x=+5.575       x=+11.0
     ┌─────────────┬─────────────┬───────────────────────────────┬──────────────────┐ z=+5.5
     │  SHL S-01   │  MED M-01   │   UNDER-STAIR MEP &           │  HEAVY STAGING,  │
     │ STORM HAVEN │  TRAUMA &   │   CENTRAL WATER/POWER RISERS  │  BULK STORAGE &  │
     │ (Unchanged) │  ER MEDBAY  │   [Stairwell down from +1.35] │  NOZZLE APRON    │
     │  (4.3x4.7)  │  [Dr.Samira]│         (col)          (col)  │  (4-Bay Racks)   │
     ├──[HATCH]────┴══[GLASS]════┘                               │                  │ z=+0.8
     │  <== BASEMENT SPINE (1.30 m clear, z ∈ [-0.65, +0.65]) ===================>  [TUNNEL H1↔H2]
     ├────────[SLIDE]──────────┬────────[SLIDE]──────────┬───[SLIDE]────────[SLIDE]─┤ z=-0.8
     │   BAY B-01 (5.28x4.3)   │   BAY B-02 (5.28x4.3)   │  BAYS B-03+B-04 MERGED   │
     │   HEAVY FAB, HYDRAULICS │   ECLSS, WATER CORE &   │     (10.85 m x 4.3 m)    │
     │   & NOZZLE REBUILD SHOP │   FSP/ROSA POWER BENCH  │  TELEOPS & WAVE 2 (H4-6) │
     │       [Nadya]           │    [Mateo & Cal]        │   CONSTRUCTION COMMAND   │
     │  • 5-axis CNC & Welder  │  • Rodwell RO/Perchl.   │  • [RIG 1] Excavator/    │
     │  • Nozzle Rebuild Jig   │  • CDRA CO2 Scrubber    │    Hauler Teleop (Cal)   │
     │  • Hydraulics & Spares  │  • 500V DC FSP/BESS     │  • [RIG 2] 3D Gantry     │
     │  • Oscilloscope Bench   │    Switchgear Monitor   │    Supervisor (Nadya)    │
     │                         │                         │  • Live H4-H6 Wall Board │
     │                         │                         │  • Structural Draft Table│
     └─────────────────────────┴─────────────────────────┴──────────────────────────┘ z=-5.1
                             SOUTH (-Z = -5.1 m)
```

#### How Each Character Shapes H1's Basement
1. **East-South Merged Bay (`B-03 + B-04`, `x ∈ [0.0, +11.0]`) — Teleoperations & Construction Command Bay:**
   - **Immediate Player Payoff:** Located right beside `Tunnel_H1_H2`. The instant the player steps through the H1 tunnel hatch from H2's basement, they see glowing multi-monitor teleop cockpits, dual HOTAS sticks, and a live wall-mounted **Wave 2 Block (H4–H6) Construction Telemetry Board** with Hab 1 crew actively running the exterior heavy equipment!
   - **Teleop Rig 1 (Excavator & Hauler — Cal's primary station):** Curved triple-monitor cockpit, dual HOTAS sticks + foot pedals, live RASSOR drum-excavator & autonomous hauler camera/grade telemetry, local sub-GHz/5.8 GHz zero-latency RF link.
   - **Teleop Rig 2 (Lavacrete 3D Gantry Supervisor — Nadya's primary station):** Curved triple-monitor + vertical schematic panel showing live wall course height `h(t)`, nozzle pressure/extrusion temperature, binder silo tonnage, and a physical red mushroom E-stop.
   - **Live H4–H6 Construction Telemetry Board:** Big wall display tracking Phase (`0–4`), active hab (`H4` / `H5` / `H6`), printed layer height, binder remaining, and **Sol countdown to Ship 5 (`Sol 864`)**.
   - **Drafting & Survey Table (East corner):** Rolled lavacrete/tunnel prints, calipers, EVA radio charging dock, spare safety helmets.
2. **West-South Bay (`B-01`, `x ∈ [-11.0, -5.575]`) — Heavy Fabrication, Hydraulics & Nozzle Rebuild Shop *(Nadya Koroleva)*:**
   - Houses manifested `H1-FAB-01` (`3,800 kg`): 5-axis bench CNC mill/lathe, TIG/laser welder, metal/PEEK 3D printer, Al/Ti/SS bar-stock racks, hydraulic press, diagnostic oscilloscope, and a dedicated **Lavacrete Print-Nozzle Rebuild Jig** (plus the high-temp basalt crucible/spinner interface for Kwame's Act II rockwool trials!).
3. **Mid-South Bay (`B-02`, `x ∈ [-5.575, 0.0]`) — ECLSS, Water Reclamation & FSP Power Control *(Mateo Delgado & Cal MacLeod)*:**
   - Houses manifested `H1-WTR-01` (`1,600 kg`) + `HAB-ECL-01`: Arcadia Rodwell ice-melt RO desalination & perchlorate ion-exchange rack, greywater reclamation pumps, CDRA CO₂ scrubber bank (Mateo's domain), plus Cal's interior **3×40 kWe FSP / ROSA / 250 kWh BESS** 500 V DC telemetry & breaker-diagnostic bench.
4. **North-Mid Enclosed Room (`MED M-01`, `x ∈ [-6.7, -2.4]`) — Flight Surgeon ER / Trauma & Medical Bay *(Dr. Samira Al-Mansoor)*:**
   - Already positioned in `site_builder.gd` directly below H1's North EVA airlock stair approach! Upgraded with a **positive-pressure sealed sliding glass/titanium partition** isolating it from shop/nozzle dust, housing manifested `H1-MED-01` (`1,850 kg`): articulated trauma/exam bed, vitals monitor, portable ultrasound, blood/water assay bench, locked pharmacy cabinet, medical autoclave, and a compact crew rehab/ergometer corner.

---

### 3. Hab 1 Living Deck Floorplan (Local `x ∈ [-11.0, +11.0]`, `z ∈ [-5.1, +5.5]`)

```text
                             NORTH (+Z = +5.5 m) — Exterior EVA Airlock
      x=-11.0       x=-4.6    x=-2.25        x=+2.25    x=+4.6               x=+11.0
     ┌──────────────┬─────────┬──────────────┬──────────┬───────────────────────┐ z=+5.5
     │  H1 LOUNGE   │ RUGGED  │  EVA AIRLOCK │  EVA     │   BUILDER GALLEY &    │
     │  L-Sectional │ MUDROOM │ (6 xEMU Suits│  TOOL &  │   SHIFT-BRIEFING      │
     │  Mateo Guitar│ DustMat │  CRW-EVA-01) │  SEAL    │   DINING TABLE        │
     │  [Quick-Chk  │ BootBrsh│              │  LOCKER  │   • 687-Sol / Ship 5  │
     │   Teleop H1] │         └──────────────┘          │     Countdown Board   │
     │  (x=-10..-8) │         [STAIRWELL z=+1.35]       │   • Coffee & Galley   │
     ├──────────────┤  HALL W  ┌──────┬──────┐  HALL E  ├───────────────────────┤ z=+0.3
     │   BERTH 2    │          │      │      │          │        BERTH 4        │
     │ Cal MacLeod  ├[S]    [S]│HYG W │HYG E │[S]    [S]┤  Dr. Samira Al-Mansoor│
     │ (FSP binders,│          │      │      │          │  (Med texts, spotless,│
     │  hi-vis vest,│          │      │      │          │   diagnostic shelf)   │
     │  tartan throw│          │      │      │          │                       │
     ├──────────────┤          │      │      │          ├───────────────────────┤ z=-2.475
     │   BERTH 1    │          │      │      │          │        BERTH 3        │
     │Nadya Koroleva├[S]       │      │      │       [S]┤    Mateo Delgado      │
     │ (Blueprints, │          │      │      │          │  (Guitar stand, water │
     │  calipers,   │          │      │      │          │   mass-balance logs,  │
     │  work gloves)│          │      │      │          │   warm terracotta)    │
     └──────────────┴──────────┴──────┴──────┴──────────┴───────────────────────┘ z=-5.1
                             SOUTH (-Z = -5.1 m)
```

#### Living Deck Character Touches
- **Ruggedized Builder Mudroom & Tool Alcoves flanking the `+Z` Airlock (`x ∈ [-4.6, -2.25]` & `[+2.25, +4.6]`):** Electrostatic boot-brush grate, spare EVA gloves/O-ring gasket drawers, torque wrenches, tether reels, and visor-cleaning kit — immediately signaling *"people who actually work outside live here."*
- **Upstairs Quick-Check Teleops Corner (`H1-TEL-01`, West Common):** Kept intact as an alert-monitoring station so a builder grabbing coffee can watch the printer gantry telemetry without running downstairs.
- **East Galley & Shift-Briefing Table:** Standard H1 galley + walnut trestle table doubling as the morning construction huddle table, backed by a wall-mounted **Wave 2 (H4–H6) Schedule & Ship 5 Countdown Whiteboard**.
- **4 Distinct Private Berths:** Same structural walls/furniture kit (`H1-BRT-01`) dressed with character props — Nadya's blueprints/calipers (B1), Cal's FSP reactor binders/hi-vis vest/tartan throw (B2), Mateo's travel acoustic guitar/water logs (B3), and Samira's spotless med-reference desk/stethoscope (B4).

---

## Section B — 2-Year (~680-Sol) Wave 2 Block (H4–H6) Construction Plan

### 1. Proposed World Site for Block 2 (`H4`, `H5`, `H6`)

Auditing `mars_surface_infra_builder.gd`, `mars_landscape_builder.gd`, and `arcadia_hirise_meta.json`:
- **Existing Block 1 (`z = 0.0`):** `H1 (-30, 0)`, `H2 (0, 0)`, `H3 (+30, 0)` on flat graded pad (`x ∈ [-54, +54], z ∈ [-24, +28]`).
- **Existing Exclusion Zones:**
  - **West Nuclear & ISRU:** `FSP-1/2/3 (-147, -30/-10/+10)`, `Sabatier (-89, -12)`, `Rodwell (-72, +8)`, `H1 Substation (-47.5, -10)`.
  - **East Solar & Comms:** `Optical Lasercomm (+49, +16)`, `Ka-Dish (+58, +8)`, `Met Mast (+56, -12)`, `ROSA Solar Field (+70..+120, -18..+24)`.
  - **North-Northeast Starship & Haul Corridor:** `ICON Project Olympus Pad (+180, +300)` (`r = 36 m` pad, `62 m` blend), rover haul road `(+50, +28) → (+160, +268)`.
  - **Nearest HiRISE Craters:** All > 1.1 km away (`Southwest Basin` at `1,168 m`, `Arcadia Bullseye` at `1,389 m`).

```text
                                 N (+Z)  ──> Starship 4 Pad (+180, +300) [~285 m NNE]
                                   │
   [OPTION A — RECOMMENDED]        │   Block 2 @ z = +54.0 m (40 m Service Avenue N of Block 1!)
      H4 (-30, +54) ══ H5 (0, +54) ══ H6 (+30, +54)   ◄── Visible immediately out EVERY +Z Airlock!
           │                  │
        (Future N-S Brick Tunnel Tie-In)
           │                  │
  [FSP x=-147]  [Rodwell]  [SEV-1 (-16,+21)] [Cart (+15,+20)] [Laser/Ka]  [ROSA x=+70..+120]
                           ═══════════════════════════════════════
   Block 1 @ z = 0.0 m:    H1 (-30, 0) ══ H2 (0, 0) ══ H3 (+30, 0)
                           ═══════════════════════════════════════
   [OPTION B — ALTERNATIVE]        │   Block 2 @ z = -42.0 m (30.8 m South Courtyard)
      H4 (-30, -42) ══ H5 (0, -42) ══ H6 (+30, -42)   ◄── Zero interference w/ N rover yard
```

- **Option A — North Avenue (`z = +54.0 m`, `H4 = (-30, +54)`, `H5 = (0, +54)`, `H6 = (+30, +54)`) *(Recommended)*:**
  - **Maximum visual payoff:** Every time the player walks out of H1, H2, or H3's `+Z` North EVA airlock (or glances out the North common windows), the active 3D Lavacrete Gantry Printer, moving excavator/hauler, and rising Block 2 walls sit **front-and-center 40 m ahead**, framed against **Starship 4** in the NNE distance!
  - **Verified Clearances:** `27+ m` north of `SEV-1 (-16, +21)` and `Utility Cart (+15, +20)`, `> 20 m` west of the Starship haul corridor (`x ≈ +62` at `z = +54`), `> 105 m` east of `FSP-1/2/3`, `> 28 m` west and north of `ROSA` (zero winter solar shadow!), and `~285 m` SW of Ship 4's pad (completely clear of Ship 5's blast plume!).
  - **Future Tunnel Tie-In:** Straight North–South basement brick tunnel from H1 or H2 (`~42 m` clear bore) forming Era 2's **Brick Grid** (`CREW_AND_OUTPOST_BIBLE.md` §1.5).
  - *Terrain Note:* Extends `mars_landscape_builder.gd`'s flat graded pad smoothly to `z = +72 m` (or grades dynamically during Phase 0!).
- **Option B — South Courtyard (`z = -42.0 m`, `H4 = (-30, -42)`, `H5 = (0, -42)`, `H6 = (+30, -42)`) *(Clean Alternative)*:**
  - Keeps the entire North rover/Starship staging apron completely untouched while placing Block 2 across a `30.8 m` south service courtyard (zero ROSA shading, `> 360 m` from Ship 4 pad).

---

### 2. Arbitrary-Speed Programmatic Architecture (`ConstructionSim`)

**Core Engineering Rule:** *Never drive 2-year construction via physics collisions, NavMesh path accumulation, or frame-dependent incremental animations* — those explode at `60×` Sky Watch or break across `+7 Sol` / `+30 Sol` bunk skips.

Instead, we build a **pure deterministic sol-clock state machine (`ConstructionSim`)**:

1. **O(1) Work-Sol Integrator (Identical Across `1×`, `60×`, or `+30 Sol` Bunk Skips):**
   ```text
   delta_work_sols = delta_sols * efficiency(power_margin, binder_stock_kg, dust_tau, teleop_shift_uptime)
   work_sols = clamp(work_sols + delta_work_sols, 0.0, 680.0)
   ```
   - Supports arbitrary forward stepping (including instant debug scrubbing to any Sol `0..680` for QA & director demos!).
   - Saved/loaded in 4 floats (`work_sols`, `binder_remaining_kg`, `nozzle_wear`, `active_pause_reason`).
2. **Pure Mathematical World Projection `apply_visual_state(work_sols, mars_clock_sec)`:**
   - **Excavation Pit & Spoil Berms (`Phase 0–1`):** Pit cut mask / sunken floor depth `d(work_sols) ∈ [0, -2.90 m]` and local borrow-berm mound height scale monotonically with `work_sols`.
   - **Continuous Layer-by-Layer 3D-Printed Walls (`Phase 2`):** Each hab's lavacrete shell (`H4 → H5 → H6`) computes exact printed height `h(work_sols) ∈ [0.0, 6.40 m]` quantized to realistic **30 mm extruded lavacrete bead courses** (driven via a lightweight world-Y clip shader + active top-bead ribbon mesh — **zero runtime CSG rebuilds!**).
   - **Gantry Printer Pose (`1×` Smooth / `Jump` Instant):** The 2× `10.2 m` bridge truss (`CON-PRT-01`) moves along `x` and its print-head sled sweeps continuously along the active wall perimeter parametric curve `P(s)` at `y = h(work_sols)` with a warm glowing fresh-bead extrusion nozzle. At `1×`–`60×` it visibly lays down bead courses; after a `+7 Sol` skip it snaps instantaneously to the exact new height & hab!
   - **Autonomous Hauler Refill Loop:** Runs a deterministic parametric spline `Excavator/Quarried Pile ↔ Gantry Mixer Silo` (`T_cycle ≈ 18 min`). Visually dumps regolith into the `1.75 m` mixer hopper at `1×`–`60×`; during large skips its cycle count mathematically advances hopper/binder consumption.
   - **Periodic Crew / Teleop Maintenance Beats:** Every ~30–40 sols, a scheduled nozzle rebuild (Nadya in Fab Shop `B-01`) or binder-bag reload (teleop/EVA) briefly pauses the gantry for ~0.5 sol until H1's routine clears it — giving H1's crew genuine visible work without forcing chores on the player.
3. **Low-Res Placeholder NPC Schedules (H1 Teleops & Construction Crew):**
   - Uses our **unskinned Pipeline B 53-bone skeleton rigs** (low-res placeholder bodies per director direction) driven by a deterministic **Sol-time schedule** (also `1×` / `60×` / bunk-skip safe!):
     - **07:30–12:30 (Shift A):** **Cal** seated at `Teleop Rig 1` (driving Excavator/Hauler), **Nadya** at `Teleop Rig 2` (supervising 3D Gantry Printer), **Mateo** in `Bay B-02` (ECLSS/Rodwell loop), **Samira** in `MED M-01`.
     - **12:30–13:30 (Midday Huddle):** All 4 gather upstairs at H1's East Dining/Briefing Table.
     - **13:30–18:00 (Shift B):** **Nadya** in `Fab Shop B-01` (nozzle rebuild / machining), **Cal** alternating `Teleop Rig 1` & `Bay B-02` power desk, **Mateo** patrolling H1/H2 water meters, **Samira** in `MED M-01` / fitness rehab.
     - **18:00–22:00 (Evening):** H1 West Lounge & Galley, then private berths `22:00–06:30`.
   - Meanwhile, the **3D Printer Gantry runs 24/7 autonomously overnight** (watched by alert monitors on H1's upstairs teleop desk & H3's SCADA!) while the autonomous hauler keeps its hopper fed.

---

### 3. Nominal 680-Sol Construction Schedule (Finished Ahead of Ship 5 at Sol 864!)

Finishing nominally at **Sol 680** builds in a realistic **~184-sol commissioning & dust-storm safety margin** before **Ship 5 arrives on `2040-05-22` (`Sol 864`)** (`docs/MANIFEST.md`).

| Phase | Sol Window | Duration | Visible Exterior State (`H4 → H5 → H6`) | H1 Crew & Bot Activity |
|---|---|---|---|---|
| **Phase 0: Survey, Grading & Borrow Prep** | **Sols 1–40** | `40 sols` | Survey stakes/beacons placed; flat pad graded; regolith stockpile berms appear; `CON-EXC-01` moves from stowed yard onto Block 2 site. | Cal drives `CON-EXC-01` from **Teleop Rig 1**; Nadya stakes layout & plans gantry rail alignment. |
| **Phase 1: Basement Pits, Sintered Slabs & Tunnel Bore** | **Sols 41–120** | `80 sols` | `3 ×` excavated `-2.9 m` basement pits appear sequentially (`H4 → H5 → H6`); microwave head (`CON-SINT-01`) sinters basalt foundation slabs; connecting brick tunnel trenches cut & arched. | Cal excavates via Rig 1; autonomous hauler dumps excavated regolith to stockpile; Nadya supervises slab sintering from Rig 2. |
| **Phase 2: 24/7 Autonomous 3D Lavacrete Printing** | **Sols 121–420** | `300 sols` (`~100 sols/hab`) | `CON-PRT-01` Gantry erected over `H4` (`121–220`), relocated to `H5` (`221–320`), then `H6` (`321–420`). Continuous horizontal lavacrete walls visibly rise course-by-course (`0 → 6.4 m`) into vaulted shells! | Printer runs 24/7 autonomously; hauler bot shuttles regolith continuously; Nadya monitors Rig 2 & rebuilds worn nozzles in `Shop B-01`; Cal manages power load during dust storms. |
| **Phase 3: Roof Sealing, Pressure Liners, Airlocks & Bulkheads** | **Sols 421–580** | `160 sols` | Gantry stowed back to yard; elastomer pressure liners, vaulted roof seals, `3 ×` titanium `+Z` EVA airlocks, inter-floor decks, and basement tunnel hatches installed; exterior pressure-test strobes active. | Nadya + Cal + Mateo run teleop crane & periodic EVA bolt-up shifts; Samira on EVA medical standby in `MED M-01`. |
| **Phase 4: MEP/ECLSS Tie-In, Fit-Out & Commissioning** | **Sols 581–680** | `100 sols` | Buried HVDC power & glycol trenches closed; interior lights turn on behind H4–H6 portholes; heated pressurized shells held at standby (`15 °C`) awaiting Wave 3 interiors on Ship 5 (`Sol 864`). | Mateo ties in H4–H6 ECLSS/water risers; Cal energizes 500 V DC feeders; H1 Telemetry Board flips to **`BLOCK 2 READY FOR WAVE 3`**. |

---

### 4. Cargo Manifest Audit (`docs/MANIFEST.csv` — Strictly `<= 100 t / Ship`)

> *Audit only — no edits made to `MANIFEST.csv` until Gate #1 approval!*

**Already Manifested & Ready on Site (Ships 1–3):**
- `CON-EXC-01` (`8,400 kg`, Ship 1) — Autonomous RASSOR Regolith Excavator
- `CON-PRT-01` (`12,500 kg`, Ship 1) — Lavacrete 3D-Printer Gantry & Mixer Silo
- `CON-SINT-01` (`1,850 kg`, Ship 1) — Microwave Basalt-Sintering Head & Brick Press
- `H1-FAB-01` (`3,800 kg`, Ship 3) — Machine Shop & CNC/Fab
- `H1-MED-01` (`1,850 kg`, Ship 3) — Level-1 Trauma Medbay
- `H1-TEL-01` (`215 kg`, Ship 3) — Upstairs Living-Deck Teleops Console

**Proposed Manifest Deltas Needed for Block 2 (`H4–H6`) — Zero Extra Starships Needed!**

| Proposed Item | Est. Mass | Target Ship (Existing Free Margin) | Purpose |
|---|---:|---|---|
| **`H1-TEL-02`** — H1 Basement Dual-Rig Teleops Bay, Live Telemetry Board & Local RF Link | `~480 kg` | **Ship 3** *(52,187 kg free)* | Outfits merged `B-03+B-04` Command Bay for Cal & Nadya. |
| **`CON-HAUL-01`** — Autonomous Tracked Regolith Hopper-Hauler Bot | `~1,850 kg` | **Ship 3** *(or Ship 1: 29,400 kg free)* | Continuous autonomous regolith refill from excavator/pile to gantry mixer silo. |
| **`CON-BIND-03`** — Lavacrete Binder, Basalt-Fiber Rebar & Sealant (Batch 3 for H4–H6) | `~16,000 kg` | **Ship 4** *(40,780 kg free)* | Pressure-rated binder for 3 new shells + tunnels (reduced vs. Batch 1+2 via H1 lessons learned). |
| **`HAB-B2-SHELL`** — Block 2 Structural Core Kit (`3 ×` Airlocks `10.8 t`, `3 ×` Pressure Liners `9.6 t`, `3 ×` Hatches/Stairs/Decks partial `~3.8 t` lightened w/ ISRU basalt planks) | `~22,500 kg` | **Ship 4** *(leaves `~2.3 t` margin!)* | Enables Phases 3–4 sealing & pressurization *before* Ship 5 lands! *(Final Block 2 berths/galleys/labs ride down on **Ship 5**, which has `50.0 t` open margin!)* |

- **Post-Delta Totals:** Ship 1 `≤ 72.5 t`, Ship 3 `≤ 50.1 t`, Ship 4 `≤ 97.7 t` — **every single Starship stays strictly `≤ 100,000 kg`!**

---

### 5. Three-Stage Execution Roadmap (`Proposal → Draft → Rough`)

1. **Stage 1 — Proposal *(This Document → Director Gate #1)*:**
   - Sign off on Hab 1's revised interior zoning (merged `B-03+B-04` Teleops Bay, positive-pressure `MED M-01`, `B-01` Shop, `B-02` ECLSS/Power, builder mudroom/berths), Block 2 site (`Option A: z = +54 m` vs. `Option B: z = -42 m`), 680-sol phase cadence, and manifest deltas.
2. **Stage 2 — Draft Specs & Architecture *(→ Director Gate #2)*:**
   - Finalize exact `site_builder.gd` Hab 1 prop coordinates & `ConstructionSim` data/save contract.
   - Log approved manifest deltas in `docs/MANIFEST.csv` and verify `<= 100 t/ship`.
   - Define the 4 H1 placeholder skeleton routines (using unskinned Pipeline B 53-bone rigs seated at Teleop Rigs 1–2, Fab Shop, Medbay, and Galley).
3. **Stage 3 — Rough Playable Vertical Slice *(→ Director Gate #3 + Godot Launch QA)*:**
   - Build Hab 1's revised interior (merged Teleops Bay with glowing rigs + live wall telemetry board, upgraded Medbay, Shop, Mudroom).
   - Implement `ConstructionSim` + live exterior Block 2 (`H4–H6`) procedural layer-clipping walls, sweeping 3D printer gantry, and autonomous hauler spline loop + debug Sol-scrubbing hotkey so Samuel can watch 2 years of construction unfold smoothly at `1×`, `60×`, or `+30 Sol` skips!
   - Spawn low-res Pipeline B placeholder NPCs running H1's teleop & shop shifts.

---

### Quick Questions for Director Gate #1
1. **Block 2 Site:** Prefer **Option A (`z = +54 m` North Avenue)** — front-and-center the moment you exit any `+Z` airlock with Starship 4 behind it — or **Option B (`z = -42 m` South Courtyard)**?
2. **Hab 1 Basement Merge:** Approve omitting the single `x = +5.575` wall in H1 to create the **wide `10.85 m` Teleoperations & Construction Command Bay** right beside `Tunnel_H1_H2`?
3. **Construction Pace & Interactivity:** Happy with **680 sols nominal** (giving a ~184-sol buffer before Ship 5 on Sol 864), and should H1's construction stay **purely autonomous background life** during Alpha, or should the player be able to optionally help (e.g., selling fresh food that boosts H1 crew shift uptime, or lending power during dust storms)?
