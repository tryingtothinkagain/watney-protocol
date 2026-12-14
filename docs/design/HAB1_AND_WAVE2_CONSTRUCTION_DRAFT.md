# Stage 2 Technical Draft — Hab 1 NOC/SOC Layout & 2-Year Wave 2 Block (H4–H6) Construction Spec

> **Status:** **Stage 2 Technical Draft (Rev 2.1) — Awaiting Director Approval Gate #2** (`docs/AGENT_GUIDE.md`, `D-006`)  
> **Scope:** Technical Design & Spec ONLY — zero Godot code, scene, mesh, or `MANIFEST.csv` edits until Gate #2 approval.  
> **Supersedes (for implementation):** [`HAB1_TELEOPS_AND_WAVE2_CONSTRUCTION_PROPOSAL.md`](HAB1_TELEOPS_AND_WAVE2_CONSTRUCTION_PROPOSAL.md) (preserved intact as Stage 1 audit record).  
> **Locked Director Inputs:** Tight `15–20 m` North Street (`H4–H6` at `z = +30.0 m`), H1 merged `B-03+B-04` **NOC/SOC & Teleops Command Bay**, clarified `B-02` **Outpost Utilities Lab** (`500 V DC` FSP/ROSA + Rodwell RO/ECLSS), **ISS-inspired Fold-Away Countermeasure Gym (`H1-GYM-01`) inside Hab 1**, embedded airlocks/doorframes during Phase 2 printing, side-cast pre-fabbed vaulted roof panels + compact `0.38 g` crane in Phase 3, **full seeded-random daily life routines (`Hab1LifeScheduler`) with emergent Cards social rule**, **constant `1.25 m/real-second` traversal speed at `1×`–`60×`**, and zero-rigging floating T-pose placeholder bodies for Stage 3 Rough.

---

## 1. Exact Outpost Geometry & Block 2 (`H4–H6`) North Street Coordinates

All coordinates are verified directly against `site_builder.gd`, `mars_landscape_builder.gd`, `mars_surface_infra_builder.gd`, and `mars_trail_signpost.gd`:

### 1.1 Block 1 vs. Block 2 Tight North Street (`30.0 m × 30.0 m` Grid)
- **Block 1 (`H1–H3`) Centers:** `H1 (-30.0, 0.0)`, `H2 (0.0, 0.0)`, `H3 (+30.0, 0.0)`
  - Block 1 outer North lavacrete wall (`H2_Z1 + WALL_T`): **`z = +5.80 m`**
  - Block 1 pressurized `+Z` EVA airlock chamber: `z ∈ [+5.80, +8.40 m]`
  - Block 1 airlock exterior porch & Mars ramp toe: **`z = +11.16 m`**
- **Block 2 (`H4–H6`) Centers *(Same `+Z` North Airlock Orientation!)*:**
  - **`H4 = (-30.0, +30.0)`**, **`H5 = (0.0, +30.0)`**, **`H6 = (+30.0, +30.0)`**
  - Block 2 outer South lavacrete wall (`30.0 - 5.10 - 0.30`): **`z = +24.60 m`**
  - Block 2 outer North lavacrete wall (`30.0 + 5.50 + 0.30`): **`z = +35.80 m`**
  - Block 2 North EVA airlock ramp toe (`30.0 + 11.16`): **`z = +41.16 m`**
- **Resulting Tight Frontier Street Clearances:**
  - **Main Wall-to-Wall Street Width (`+5.80 m` → `+24.60 m`):** **`18.80 m`** *(squarely inside Director's `15–20 m` target!)*
  - **Clear Street Width Past Block 1 Airlock Ramp Toe (`+11.16 m` → `+24.60 m`):** **`13.44 m`** — enough for the `CON-PRT-01` gantry south rail (`z ≈ +22.2 m`, `2.4 m` off the South wall) PLUS a `~6 m` rover/hauler haul lane PLUS safe pedestrian apron!
  - **Why Same `+Z` Orientation Beats 180°-Flipped:** Keeping Block 2's airlocks on `+Z` (facing North toward Ship 4) keeps Block 2's South wall completely flush — avoiding two opposing `5.36 m` airlock porches pinching the street down to `< 8.5 m`.
  - **Bonus — Perfect `30 m × 30 m` Outpost Grid:** Matches `HAB_SPACING_X = 30.0 m` identically, giving Era 2's N–S brick tunnel (`H1↔H4` or `H2↔H5`, `~18.8 m` clear bore!) clean orthogonal geometry!

### 1.2 Exterior Collision Audit & Minor Parking Shifts
| Existing Asset | Current `(x, z)` | Clearance to Block 2 (`z_south = +24.60 m`) | Stage 3 Action |
|---|---|---|---|
| `MarsTrailheadSignpost` | `(+4.2, +15.2)` | **`9.40 m` clear** of H5 wall (`7.0 m` clear of gantry rail) | **Keep untouched!** |
| `H2 Exterior Cal Post` (`HYD-POST-01`) | `(+2.0, +14.0)` | **`10.60 m` clear** of H5 wall | **Keep untouched!** |
| `SEV-1 Pressurized Rover` + `Bollard` | `(-16.0, +21.0)` / `(-19.6, +18.2)` | Only `~1.2 m` south of gantry rail (`+22.2 m`) — too tight! | **Shift `~5 m` S/W → `(-17.5, +16.0)` / `(-21.0, +14.2)`** (`6+ m` clear of both H1/H2 ramps & gantry rail!) |
| `Utility Cart & Trailer` | `(+15.0, +20.0)` | Only `~2.2 m` south of gantry rail | **Shift `4 m` S → `(+15.5, +16.0)`** (symmetric w/ SEV-1!) |
| `Stowed 3D Gantry` (`CON-PRT-01`) | `(-49.0, +16.5)` | Moves onto active `H4→H5→H6` rails in Phase 2 | Stowed at `(-49.0, +16.5)` during Phases 0, 1, 3, 4 |
| `Side Roof Casting & Curing Jig` *(NEW)* | — | Placed on West Construction Apron at **`(-52.0, +30.0)`** (`10.7 m` west of H4; shifts/stages beside active hab) | Flat graded apron + compact `0.38 g` jib crane (`CON-CRN-02`) |
| `Starship Haul Corridor` | `(+50, +28) → (+160, +268)` | `~8.7 m` east of H6 east wall (`+41.3`) | Shift south anchor `6 m` East → **`(+56, +28)`** (`~14.7 m` clear of H6!) |
| `FSP-1/2/3`, `Rodwell`, `Sabatier`, `Lasercomm`, `Ka-Dish`, `ROSA` | West `x ≤ -47.5` / East `x ≥ +49` | `16–105+ m` clear; **zero solar shading on ROSA** | **Keep untouched!** |
| `Flat Graded Pad` (`mars_landscape_builder.gd`) | `x ∈ [-54, +54], z ∈ [-24, +28]` | Needs North extension to cover H4–H6 + ramps + West casting apron | Extend `PAD_Z_MAX` from `+28.0` → **`+46.0`** (and West apron to `x = -60` for `z ∈ [+20, +42]`) |

```text
                                 N (+Z)  ──> Ship 4 / Olympus Pad (+180, +300) [~305 m NNE]
                                   │
   [Side Roof Casting Jig]         │   Block 2 @ z = +30.0 m (S wall = +24.6 m, N ramp = +41.2 m)
   (-52, +30) + 0.38g Crane ──►  ┌────────┐  ┌────────┐  ┌────────┐  ◄── Haul Road (+56,+28)→
                                 │H4(-30) │══│ H5 (0) │══│H6(+30) │
                                 └────────┘  └────────┘  └────────┘
        ◄── 18.80 m Wall-to-Wall North Street (13.44 m clear past Block 1 airlock ramps!) ──►
              SEV-1 (-17.5,+16)   Signpost (+4.2,+15.2)   Cart (+15.5,+16)
                                 ┌────────┐  ┌────────┐  ┌────────┐
   [FSP x=-147]  [Rodwell]       │H1(-30) │══│ H2 (0) │══│H3(+30) │  [Laser/Ka]  [ROSA x=+70..120]
                                 └────────┘  └────────┘  └────────┘
                                 Block 1 @ z = 0.0 m (N wall = +5.8 m, N ramp = +11.16 m)
```

---

## 2. Revised Hab 1 Interior Spec (`x = -30.0 m`, Exact `22.0 m × 10.6 m` Shell)

Zero outer shell, roof, stairwell, or tunnel rework in `site_builder.gd` — only **1 interior partition omission** (`x = +5.575` on H1 Basement South) + upgraded glass medical seal on `MED M-01` + tailored room props!

### 2.1 Hab 1 Basement (`_build_h1_basement()` — Local `x ∈ [-11.0, +11.0]`, `z ∈ [-5.1, +5.5]`)

```text
                             NORTH (+Z = +5.5 m) — Airlock Overhead
      x=-11.0       x=-6.7        x=-2.4        x=0.0          x=+6.7         x=+11.0
     ┌─────────────┬─────────────┬───────────────────────────────┬──────────────────┐ z=+5.5
     │  SHL S-01   │  MED M-01   │   UNDER-STAIR MEP,            │  ISS FOLD-AWAY   │
     │ STORM HAVEN │  ER/TRAUMA  │   STAIRWELL (z=+1.35) &       │  COUNTERMEASURE  │
     │ (Unchanged) │ [Dr.Samira] │   BULK STORAGE (Bays 1-2)     │  GYM (H1-GYM-01) │
     │             │             │         (col)          (col)  │  T2/CEVIS/E4D    │
     ├──[HATCH]────┴══[GLASS]════┘                               │  (Solid Slab!)   │ z=+0.8
     │  <== BASEMENT SPINE (1.30 m clear, z ∈ [-0.65, +0.65]) ===================>  [TUNNEL→H2]
     ├────────[SLIDE]──────────┬────────[SLIDE]──────────┬───[SLIDE]────────[SLIDE]─┤ z=-0.8
     │   BAY B-01 (5.28x4.3)   │   BAY B-02 (5.28x4.3)   │  BAYS B-03+B-04 MERGED   │
     │   MACHINE, FAB &        │   OUTPOST UTILITIES LAB │     (10.85 m x 4.3 m)    │
     │   NOZZLE REBUILD SHOP   │   (Water/ECLSS & Power) │  NOC / SOC & HEAVY-EQUIP │
     │       [Nadya]           │     [Mateo & Cal]       │   TELEOPS COMMAND BAY    │
     │  • 5-axis CNC & Welder  │  • Rodwell RO/Perchl.   │  • [RIG 1] Excavator/    │
     │  • Nozzle Rebuild Jig   │  • ECLSS/CDRA Manifold  │    Hauler Teleop (Cal)   │
     │  • Hydraulics & Spares  │  • 500V DC HVDC Micro-  │  • [RIG 2] 3D Gantry &   │
     │  • Oscilloscope Bench   │    grid Inverter/Load   │    Crane Teleop (Nadya)  │
     │                         │    Balancing Bench      │  • Live NOC/SOC Wall     │
     └─────────────────────────┴─────────────────────────┴──────────────────────────┘ z=-5.1
                             SOUTH (-Z = -5.1 m)
```

| Room / Bay (Exact Local Bounds) | Owner | Key Props & Functional Identity |
|---|---|---|
| **`B-03 + B-04` Merged (`x ∈ [0.0, +11.0], z ∈ [-5.1, -0.8]`) — NOC / SOC & Teleops Command Bay** | **Cal & Nadya** *(Shared H1 Ops)* | **Two full low-latency RF Teleop Cockpits** (`Rig 1` at `x = +2.8, z = -3.8` for Excavator/Hauler; `Rig 2` at `x = +7.4, z = -3.8` for 3D Gantry/Crane — curved triple monitors, dual HOTAS, foot pedals, red E-stop). **Wide `3.6 m × 1.3 m` Live NOC / SOC Wall Display** on West divider wall (`x = +0.20, z = -2.95`) showing live `500 V DC` FSP/ROSA grid load, comms/security alerts, and **Block 2 (`H4–H6`) phase, wall height `h(t)`, roof panel count & Sol countdown to Ship 5 (`Sol 864`)**. Drafting/survey table at East wall (`x = +9.8, z = -2.8`). |
| **`B-02` (`x ∈ [-5.575, 0.0], z ∈ [-5.1, -0.8]`) — Outpost Utilities Lab (Water/ECLSS & Power Distribution)** | **Mateo & Cal** | Explains the outpost's physical backbone plainly: the **3×40 kWe FSP nuclear reactors + 320 m² ROSA solar field** feed a **`500 V DC` outpost microgrid**. **West bench (Mateo):** Rodwell glacial-ice RO desalination & perchlorate ion-exchange skid, potable/greywater manifold, CDRA CO₂ scrubber test rig (`H1-WTR-01`). **East bench (Cal):** `500 V DC → 120 V DC / 208 V 3-ph` HVDC inverter, breaker & load-balancing diagnostic workbench + BESS health monitor. |
| **`B-01` (`x ∈ [-11.0, -5.575], z ∈ [-5.1, -0.8]`) — Machine, Fabrication & Nozzle Rebuild Shop** | **Nadya** | Manifested `H1-FAB-01` (`3,800 kg`): 5-axis bench CNC mill/lathe, TIG/laser welder, metal/PEEK 3D printer, hydraulic press, Al/Ti/SS bar stock, oscilloscope, and a dedicated **Lavacrete Print-Nozzle Rebuild Jig** (plus basalt-fiber/kiln prep tooling). |
| **`NE Gym Alcove` (`x ∈ [+7.2, +10.9], z ∈ [+2.8, +5.4]`) — ISS-Inspired Fold-Away Countermeasure Gym (`H1-GYM-01`)** | **All Crew** *(Medical: Dr. Samira)* | **Replaces H2's unneeded agronomy-salt rack in H1 (`hab_utilities_builder.gd` Bay 3 + open `x = +7.25..+9.45` North wall)!** Anchored directly on the **solid sintered-basalt basement slab** (zero treadmill vibration shaking the suspended upper living deck!), `5 m` from `Tunnel_H1_H2` and right across from `MED M-01` for Dr. Samira's bone/cardio checkups:<br>• **Fold-Down Vibration-Isolated Treadmill (`ISS T2 / COLBERT`-inspired, North wall `x = +7.35..+8.55, z = +5.35`):** Tilts vertically flush against the lavacrete wall (`0.38 m` stowed depth) → folds down onto elastomeric isolation mat (`2.05 × 0.90 m`) with pneumatic/bungee Subject Load Device (SLD) waist-shoulder harness loading `~0.4–0.5 g` on top of Mars `0.38 g` (`~0.85 g` effective tibial bone loading!).<br>• **Wall-Stowing Cycle Ergometer (`ISS CEVIS`-inspired, North wall `x = +8.85..+9.75, z = +5.35`):** Compact pivoting flywheel ergometer (`25–350 W`) that folds flat against the bulkhead when stowed.<br>• **Wall-Mounted Flywheel/Cable Resistive Rack (`ISS ARED / NASA E4D`-inspired, East wall `x = +10.85, z = +3.1..+4.7`):** Dual-flywheel magnetic pulley + squat/deadlift/row bar anchored to a bolted floor plate (`~140 kg` — zero 200 kg cast-iron plate stacks!). |
| **`MED M-01` (`x ∈ [-6.7, -2.4], z ∈ [+0.8, +5.5]`) — Positive-Pressure ER / Trauma & Medical Bay** | **Dr. Samira** | Positive-pressure **sealed sliding glass/titanium partition** isolating it from shop/nozzle dust. Houses `H1-MED-01` (`1,850 kg`): articulated trauma bed, vitals monitor, portable ultrasound, blood/water assay bench, locked pharma vault, and medical autoclave. |
| **`SHL S-01` (`x ∈ [-11.0, -6.7], z ∈ [+0.8, +5.5]`) — Storm Haven** | Shared | Existing heavy slate-titanium pressure hatch + `HAB-STM-01` radiation shelter kit (unchanged). |

### 2.2 Hab 1 Living Deck (`_build_h1_living()`)
- **Hab 1 Living Deck (Same `{B1/B2 | Hyg W || Hyg E | B3/B4}` footprint):**
  - **Airlock Flanking Mudroom & EVA Tool Lockers (`x ∈ [-4.6, -2.25]` & `[+2.25, +4.6], z ∈ [+4.2, +5.5]`):** Electrostatic dust-wipe mat, boot-brush grate, spare EVA gloves/O-ring drawers, torque wrenches, tether reels.
  - **West Common:** Existing quick-check Teleops Desk (`H1-TEL-01`) for coffee-break gantry monitoring + L-sectional lounge (Mateo's acoustic guitar + shared wall TV/movie screen for evening rec!).
  - **East Common:** Builder Galley + Shift-Briefing Walnut Trestle Table (doubles as the evening **Cards** table when `≥ 2` crew roll cards!) + wall-mounted **Wave 2 (`H4–H6`) Countdown Whiteboard**.
  - **4 Character Berths:** **B1 (SW)** Nadya (blueprints, calipers, work gloves) · **B2 (NW)** Cal (FSP microgrid binders, hi-vis vest, tartan throw) · **B3 (SE)** Mateo (guitar stand, water mass-balance logs) · **B4 (NE)** Dr. Samira (spotless medical reference desk, stethoscope).
- **Why Basement NE Beats Upstairs for `H1-GYM-01`:** Wave 1 lived in Hab 1 alone for **two full years (`2036–2037`)** before Wave 2 landed — they *had* to have a real countermeasure gym on **Ship 3**. Placing the fold-away T2/CEVIS/E4D suite on the solid basement foundation slab eliminates treadmill vibration through the composite inter-floor deck, clears the upstairs lounge/teleop layout, keeps Samira's `MED M-01` steps away, and puts it right beside `Tunnel_H1_H2` for H2/H3 visitors too!

---

## 3. Hyper-Realistic 680-Sol Wave 2 (`H4–H6`) Construction Sequence

Nominal build completes at **Sol 680**, preserving a realistic **~184-sol commissioning & dust-storm margin** before **Ship 5 lands on `2040-05-22` (`Sol 864`)** (`docs/MANIFEST.md`).

| Phase | Sol Window | Physical Milestones (100% Observable Outside!) | Teleop / Autonomous Execution |
|---|---|---|---|
| **Phase 0: Survey, Grading & Apron Prep** | **Sols 1–40** (`40 sols`) | Survey beacons staked at `H4/H5/H6` (`z = +30.0 m`); North Street & West Casting Apron (`-52, +30`) graded flat; borrow-spoil mound builds; `CON-EXC-01` moves from stowed yard onto site. | **Cal** drives `CON-EXC-01` from **NOC Rig 1**; **Nadya** validates alignment & sets gantry rail anchors. |
| **Phase 1: Basement Pits, Sintered Slabs & Tunnel Trenches** | **Sols 41–120** (`80 sols`) | `3 ×` basement pits (`-2.9 m`) excavated sequentially (`H4→H5→H6`); microwave head (`CON-SINT-01`) sinters basalt floor slabs; N–S & E–W brick tunnel trenches cut and arched. | **Cal** runs RASSOR excavator via Rig 1; **`CON-HAUL-01`** autonomously shuttles spoil to borrow pile; **Nadya** monitors sintering via Rig 2. |
| **Phase 2: 24/7 Lavacrete Wall Printing w/ Embedded Airlocks & Doorframes** | **Sols 121–420** (`300 sols`: `~100 sols/hab`) | **CRITICAL REALISM:** Before the printer reaches sill height on each hab (`H4: 121–220`, `H5: 221–320`, `H6: 321–420`), **titanium `+Z` EVA airlock bulkheads (`HAB-B2-AIRL`), tunnel rings, and steel interior doorframes are positioned onto the sintered slab/deck**. `CON-PRT-01` gantry then prints **24/7**, extruding `30 mm` lavacrete bead courses (`0 → 6.40 m`) *directly around and locking the embedded frames/airlocks into the monolithic wall*! Meanwhile, **vaulted roof frame panels (`HAB-B2-ROOF`) begin side-casting & curing** in the West Casting Jig (`-52, +30`)! | Gantry prints autonomously 24/7; **`CON-HAUL-01`** continuously refills the `1.75 m` mixer silo from the regolith pile; **Nadya** monitors Rig 2 & performs scheduled nozzle rebuilds in `Shop B-01`; **Cal** balances `500 V DC` FSP/BESS load in `B-02`. |
| **Phase 3: Pre-Fab Side-Cast Roof Hoist, Sealing & Structural Decks** | **Sols 421–580** (`160 sols`) | Gantry stows back to `(-49, +16.5)`. Cured vaulted lavacrete roof panels (`12/hab`, weighing only `~530 kgf` each in `0.38 g` Mars gravity!) are lifted out of the **Side Casting & Curing Jig** using the **compact low-mass `0.38 g` Truss Jib Crane (`CON-ROOF-01`, geared manual/electric hoist)** and lowered cleanly onto EPDM roof gaskets! Elastomer pressure liners (`HAB-B2-LIN`), inter-floor decks, stairs & hatches installed; exterior pressure-test strobes flash. | **Nadya & Cal** operate crane/teleop hoist + periodic EVA bolt-up shifts; **Dr. Samira** on EVA trauma standby in `MED M-01`. |
| **Phase 4: MEP/ECLSS Tie-In & Standby Commissioning** | **Sols 581–680** (`100 sols`) | Buried `500 V DC` power feeder & glycol/water trenches backfilled from H1 Substation; interior warm lighting turns on behind H4–H6 portholes; pressurized shells held at `15 °C` standby awaiting Wave 3 interiors on **Ship 5 (`Sol 864`)**. | **Mateo** ties in water/ECLSS loops; **Cal** energizes H4–H6 breakers; **H1 NOC Wall** flips to **`BLOCK 2 READY FOR WAVE 3`**. |

---

## 4. Arbitrary-Speed Programmatic Architecture (`ConstructionSim` + `Hab1LifeScheduler`)

Designed so **`1×` real-time**, **`60×` Sky Watch**, **`+30 Sol` bunk skips**, and **debug Sol scrubbing** produce identical deterministic results with zero physics/NavMesh fragility:

### 4.1 `ConstructionSim` (`game/scripts/sim/construction_sim.gd` — Stage 3 Target)
- **State Dictionary (4-float Save/Load footprint):**
  ```gdscript
  {
    "work_sols": 0.0,           # Effective progress in [0.0, 680.0]
    "binder_remaining_kg": 16000.0,
    "active_hab_idx": 0,        # 0=H4, 1=H5, 2=H6
    "status_code": "ACTIVE"     # ACTIVE | NOZZLE_MAINT | DUST_THROTTLE | COMPLETE
  }
  ```
- **O(1) Time Integration (`step(delta_sols)`):**
  - `eff = power_factor * dust_factor * crew_uptime_factor` (always `1.0` nominal in Alpha Stage 3 unless dust event active; ready for optional player synergies later!).
  - `work_sols = clampf(work_sols + delta_sols * eff, 0.0, 680.0)`
- **Pure Visual Projection (`apply_visuals(work_sols, total_mars_seconds)`):**
  - **Walls (`H4–H6`):** Pre-built static hab shell meshes driven by a lightweight **world-Y clip shader** (`u_print_clip_y = wall_y0 + floor(h / 0.03) * 0.03` — crisp quantized `30 mm` bead courses, **0 runtime CSG rebuilds!**). Embedded airlocks & doorframes toggle visible at `h >= 0.0` (before wall extrusion wraps past sill height!).
  - **Gantry (`CON-PRT-01`):** Snaps cleanly to active hab `x ∈ {-30, 0, +30}` during Phase 2; nozzle sled moves smoothly along the rectangular wall perimeter spline `P(fmod(total_mars_seconds * speed, perim))` at `y = u_print_clip_y` with warm fresh-extrusion glow.
  - **Autonomous Hauler (`CON-HAUL-01`):** Deterministic closed spline `Borrow Pile (-48, +26) ↔ Active Gantry Mixer Silo` (`T_cycle = 1080 s`); tilts dump bed briefly at the silo (`u ∈ [0.46, 0.54]`).
  - **Side Roof Casting Jig & Compact `0.38 g` Crane (`Phase 2–3`):** Shows cured vaulted roof panels stacked in the jig (`-52, +30`), and during Phase 3 animates panels seating onto H4→H5→H6 (`0/12 → 12/12`) as the jib boom slews over the active hab!
  - **NOC Live Wall Display:** Updates a `SubViewport` / label texture directly from `ConstructionSim.get_telemetry_summary()` (Phase, active Hab, `h(t)` m, roof panels `k/36`, binder `kg`, Sols to Ship 5).

### 4.2 Full Daily Life Routines, Seeded Randomness & Emergent Group Social Rules (`Hab1LifeScheduler`)
Per Director guidance, Stage 3 represents Hab 1's 4 crew (`Nadya`, `Cal`, `Mateo`, `Dr. Samira`) as **4 lightweight floating T-pose placeholder bodies** (color-coded w/ floating nametags + live current-activity tag, **zero skeleton/rigging overhead!**) driven by a rich, **save/load-deterministic daily life scheduler**:

- **Deterministic Per-Sol Seeded Randomness:** Each Sol generates every crewmember's daily schedule once from `rng.seed = hash(sol_index, crew_id)` (plus a shared `hash(sol_index, "H1_SOCIAL")` roll for group activities) — so reloading a save reproduces the exact same day, while *no two days look identical* and nobody moves in robotic lockstep!
- **Personal Baselines + Daily Jitter (`±15–25 min`):**
  - **Nadya** *(Early Riser — baseline `05:25`, bed `21:55`)* · **Cal** *(Steady — baseline `05:45`, bed `22:15`)* · **Samira** *(Crisp — baseline `05:35`, bed `22:05`)* · **Mateo** *(Night Owl — baseline `06:00`, bed `22:35`)*

| Daily Block (LMST, Staggered per Crew) | Stations & Emergent Coordination Rules |
|---|---|
| **1. Pre-Dawn Wake (`05:20–06:15`)** | Individual staggered wake inside private Berth (`B1–B4`). |
| **2. Morning Bathroom / Hygiene Queue (`~15–20 min`)** | Queries H1's `HYG W` / `HYG E` occupancy! If a crewmember's preferred pod is occupied, they check the other pod; if **both** are occupied, they grab coffee in H1 Galley first and retry when free! |
| **3. Breakfast & Morning Chat (`~20–35 min`)** | Staggered arrival at H1 East Galley counter & Dining Table; natural overlapping 2–4 person coffee chat. |
| **4. Morning Work Shift 1 (`~07:15–12:00`)** | **Cal:** NOC Rig 1 *(Excavator/Hauler)* / `B-02` Power · **Nadya:** NOC Rig 2 *(Gantry/Crane)* / `B-01` Shop · **Mateo:** `B-02` Rodwell RO/ECLSS / Storage · **Samira:** `MED M-01` Trauma Bay / Wellness check. |
| **5. Lunch Break (`~12:00–13:15`, `±15 min` staggered)** | H1 Galley & Dining Table (brief overlapping midday shift huddle). |
| **6. Afternoon Work Shift 2 (`~13:15–18:00`)** | **Nadya:** `B-01` Fab & Nozzle Rebuild Shop / NOC Rig 2 · **Cal:** `B-02` `500 V DC` Microgrid / NOC Rig 1 · **Mateo:** `B-02` ECLSS / H1↔H2 Spine water meters · **Samira:** `MED M-01` / afternoon Gym check. |
| **7. Dinner (`~18:00–19:15`, staggered)** | H1 East Galley & Dining Table. |
| **8. Evening Recreation (`~19:15–21:30`, Weighted Roll + Group Rules!)** | Each crewmember draws weighted evening rec choices: **`GYM`** (max **2 concurrent slots** in `H1-GYM-01` — T2 treadmill / CEVIS bike / E4D rack visually deploy from stowed wall position while occupied!), **`TV_MOVIES`** (H1 West Lounge sofa), **`READING`** (Berth desk or Lounge), or **`CARDS`** (H1 East Dining Table).<br>**STRICT EMERGENT CARDS RULE:** A Cards session **ONLY** starts if **`≥ 2` crew members** independently roll `CARDS` during overlapping rec windows! If only 1 person wants Cards, they gracefully fall back to their #2 solo pick (`READING`, `TV_MOVIES`, or open `GYM` slot) — nobody ever plays solo poker! |
| **9. Evening Hygiene → Bed (`~21:45–22:45`, staggered)** | Quick `HYG W`/`HYG E` stop (occupancy-aware) → return to private Berth (`B1–B4`). |

### 4.3 Constant Real-World Traversal Speed Rule (`1×`–`60×` Safe!)
> **Hard Engine Contract (Director Lock):**  
> **NPC ground traversal speed is ALWAYS fixed in real-world seconds — NEVER scaled by `MarsClock.time_scale`!**

- **Constant Speed:** `WALK_SPEED_REAL_MPS = 1.25 m/s` integrated strictly against **unscaled wall-clock `delta`** (`delta_real`), walking smoothly along H1's lightweight 3D waypoint graph (Berths ↔ Hallways ↔ Common ↔ 56.2° Stairwell ↔ Basement Spine ↔ Bays/Gym).
- **Dynamic Target Polling:** Every frame, each NPC queries `target_station = life_scheduler.get_current_station(crew_id, current_mars_sol_minutes)` and steers smoothly toward `target_station` at `1.25 m/real-second`:
  - **At `1×` (Normal):** NPCs complete every activity naturally (full breakfast, full 5-hour NOC shift, full 45-min gym workout or group cards game).
  - **At `60×` (Sky Watch):** Zero comical "Benny Hill" speed-blur! An NPC wakes up, walks out their berth door at calm `1.25 m/s`, and by the time they reach the hallway it's already Shift 1 — so they smoothly redirect down the stairs to their NOC console; by the time they arrive near evening, they calmly turn back toward the galley/berth, gracefully skipping short intermediate stops!
  - **On Discrete Bunk Skips (`+¼ / +1 / +3 / +7 Sols`):** Instant deterministic snap directly to the exact target station waypoint for the new Sol & minute (and gym machines cleanly fold stowed/deployed to match occupancy!).

---

## 5. Realistic Future Player-Synergy Roadmap *(Purely Autonomous in Alpha!)*

During Alpha Stage 3, Block 2 construction runs **100% autonomously** on its 680-sol clock so the player never has forced construction chores. Later (post-Rough / M3–M4), three hard-sci-fi synergies — backed by our Science Consultant's companion study [`docs/science/CONSTRUCTION_POWER_AND_GREYWATER_MATH.md`](../science/CONSTRUCTION_POWER_AND_GREYWATER_MATH.md) — can optionally tie the player's lab into the build:

1. **Off-Peak `500 V DC` Power Sharing (Cal's Microgrid):** The `120 kWe` FSP bus (`80 kWe` firm) sees real load peaks when the microwave sinterer (`CON-SINT-01`) and 3D printer run concurrently during winter/dust storms (exact kWe budgets modeled in `CONSTRUCTION_POWER_AND_GREYWATER_MATH.md`). Shifting your grow-light photoperiod to off-peak hours frees kWe on Cal's bus — earning a **reduced off-peak `$/kWh` rate** and preventing dust-storm build throttling.
2. **Shared RO Water, Greywater/Duckweed Biofilter & Peristaltic/Binder-Pump Spares (Mateo & Nadya):** Lavacrete binder dosing uses positive-displacement peristaltic/progressive-cavity pumps just like your basement doser, and high-throughput hab water polishing can eventually tie into **greywater/duckweed biofiltration** (`CONSTRUCTION_POWER_AND_GREYWATER_MATH.md`). Lending spare tubing/seals or reclaimed condensate when a binder pump wears out avoids a `3–5 sol` gantry pause for a site-contractor bounty (`$`) or shop credit.
3. **Shared Basalt-Kiln & Chopped Basalt-Fiber Rebar Synergy (Kwame + Nadya):** When you and Kwame crack **in-situ Martian basalt wool** in Act II, the same fluxed basalt melt can co-produce **chopped basalt-fiber rebar** for Nadya's lavacrete walls — reducing Earth binder consumption on `H5`/`H6` (**with the player explicitly paying the real Mars `$/kWh` electricity cost of running the basalt kiln!**).

*(Note: Crew nutrition / fresh produce remains a core **morale, medical & local `$` sales** loop — not a magic construction speed buff, keeping any minor fatigue-relief effect strictly flavor/easter-egg level.)*

---

## 6. Exact `docs/MANIFEST.csv` Delta Preview *(Audit Only — Zero Edits Until Gate #2!)*

Existing baseline (`docs/MANIFEST.md`): Ship 1 `70,600.0 kg` (`29.4 t` free) · Ship 2 `77,854.0 kg` (`22.1 t` free) · Ship 3 `47,813.1 kg` (`52.2 t` free) · Ship 4 `59,219.9 kg` (`40.8 t` free) · Ship 5 `50,000.0 kg` reserved (`50.0 t` open).

| Proposed SKU | Ship # | Window | Item Description | Qty | Unit (kg) | Total (kg) | Location / Notes |
|---|---:|---:|---|---:|---:|---:|---|
| **`H1-TEL-02`** | **3** | 2035 | H1 Basement NOC/SOC Dual-Rig Teleops Console Suite, Live Status Wall & Local RF Link | 1 | `520.0` | **`520.0`** | H1 Merged Bay `B-03+B-04` |
| **`H1-GYM-01`** | **3** | 2035 | H1 ISS-Inspired Fold-Away Countermeasure Gym (T2-Mars fold-down treadmill + SLD harness `165 kg`, wall-stowing CEVIS cycle ergometer `45 kg`, E4D-class flywheel/cable resistive rack `140 kg`, mounts/telemetry `40 kg`) | 1 | `390.0` | **`390.0`** | H1 Basement NE Solid-Slab Gym Alcove (flown on Ship 3 so Wave 1 has 2-year 0.38 g countermeasure!) |
| **`CON-HAUL-01`** | **3** | 2035 | Autonomous Tracked Regolith Hopper-Hauler Bot (`1.2 t` basalt dump bed, LiDAR, dock) | 1 | `1,850.0` | **`1,850.0`** | Block 2 Site (`-48, +26`) ↔ Gantry Silo |
| **`CON-ROOF-01`** | **3** | 2035 | Pre-Fab Roof-Panel Side Casting & Thermal Curing Jig (`270 kg`) + Compact `0.38 g` Truss Jib Crane & Geared Hoist (`650 kg`) | 1 | `920.0` | **`920.0`** | West Casting Apron `(-52, +30)` |
| **`CON-BIND-03`** | **3** | 2035 | Earth-Imported Lavacrete Binder, Basalt-Fiber Rebar & Sealant (Batch 3 — pre-staged dry for H4–H6) | 1 | `16,000.0` | **`16,000.0`** | H1 Yard / Block 2 Silo |
| **`HAB-B2-AIRL`** | **3** | 2035 | Block 2 Prefab Titanium EVA Airlocks (`3 × 3,600 kg`) + Embedded Steel Door Bucks (`3 × 240 kg`) | 3 | `3,840.0` | **`11,520.0`** | Embedded during Phase 2 printing (`H4–H6`) |
| **`HAB-B2-ROOF`** | **4** | 2037 | Block 2 Pre-Fabbed Vaulted Roof Frame Shells (`36 × 100 kg` empty composite/Al frames filled w/ ISRU lavacrete + EPDM gaskets) | 36 | `100.0` | **`3,600.0`** | Side Casting Jig → `H4–H6` Roofs (Phase 3) |
| **`HAB-B2-LIN`** | **4** | 2037 | Block 2 Multi-Layer Airtight Vapor-Barrier Pressure Liners & Tunnel Seals (`H4–H6`) | 3 | `3,200.0` | **`9,600.0`** | `H4–H6` Pressure Envelopes (Phase 3) |
| **`HAB-B2-DECK`** | **4** | 2037 | Block 2 Inter-Floor Decks (`10.2 t`), Stairs (`2.16 t`), Pressure Hatches (`1.155 t`), Sliding Doors (`1.815 t`) & LED Kits (`1.14 t`) | 1 | `16,470.0` | **`16,470.0`** | `H4–H6` Structural Fitout (Phase 3–4) |
| **`ISRU-HAB-02`** | **4** | 2037 | Block 2 3D-Printed Lavacrete Shells, Side-Cast Lavacrete Roof Concrete & Brick Tunnels (`~1,400 t` local basalt) | 3 | `0.0` | **`0.0`** | `ISRU` (`0 kg` Earth launch cap) |

### Post-Delta Mass Verification (`<= 100,000 kg / Ship`)
- **Ship 1 (2031):** `70,600.0 kg` (**`70.6%`** — unchanged)
- **Ship 2 (2033):** `77,854.0 kg` (**`77.9%`** — unchanged)
- **Ship 3 (2035):** `47,813.1 + 31,200.0 =` **`79,013.1 kg`** (**`79.0%`** — **`20,986.9 kg` margin!**)
- **Ship 4 (2037):** `59,219.9 + 29,670.0 =` **`88,889.9 kg`** (**`88.9%`** — **`11,110.1 kg` margin!**)
- **Ship 5 (2039/2040):** `50,000.0 kg` reserved (**`50.0%`** — brings Wave 3's 12 settlers + H4–H6 personal berths, galleys & specialized lab racks!)

---

## 7. Stage 3 Rough Implementation Checklist *(Blocked Until Director Gate #2 Approval!)*

Once Samuel approves **Gate #2**, Stage 3 Rough executes cleanly in 4 modular passes:
1. **Manifest Commit:** Append the 10 verified rows above to `docs/MANIFEST.csv` and confirm `<= 100 t/ship`.
2. **Hab 1 Interior Pass (`site_builder.gd`):** Omit `x = +5.575` divider in H1 basement; build `NOC/SOC Teleops Command Bay` (`Rig 1`, `Rig 2`, live NOC wall), `B-02 Outpost Utilities Lab`, `B-01 Fab/Nozzle Shop`, **NE Basement ISS Fold-Away Gym (`H1-GYM-01`: T2-Mars treadmill, CEVIS bike, E4D resistive rack)**, positive-pressure glass `MED M-01`, and H1 mudroom/berth accents.
3. **Exterior Terrain + `ConstructionSim` Pass:** Extend flat North pad (`PAD_Z_MAX = +46.0`), shift `SEV-1` & `Utility Cart` to `z = +16.0`, add `ConstructionSim` (O(1) deterministic sol-clock), layer-clipping `H4–H6` shells with embedded Phase 2 airlocks/doorframes, sweeping `CON-PRT-01` gantry, `CON-HAUL-01` spline loop, West Side Casting Jig + compact `0.38 g` crane, and a debug Sol-scrubbing hotkey for instant QA!
4. **Placeholder Crew Pass (`Hab1LifeScheduler`):** Spawn 4 lightweight color-coded floating T-pose placeholder bodies (`Nadya`, `Cal`, `Mateo`, `Dr. Samira`) running full seeded-random daily life routines (pre-dawn wake → hygiene queue → breakfast → shifts → meals → evening rec w/ Gym & `≥ 2` Cards rule → bed) at **constant `1.25 m/real-second` speed** across `1×`–`60×` + instant Bunk Skip snaps → verify headless tests + live Godot launch!
