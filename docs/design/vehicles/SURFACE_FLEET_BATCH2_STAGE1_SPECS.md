# Stage 1 Mechanical Engineering & Visual Reference Specs — Batch 2: Martian Additive-Construction Gantry & Surface Mobility Fleet

> **Pipeline Stage:** **Stage 1 — Engineering & Visual Spec** *(3-Stage Asset Creation Pipeline: Stage 1 Spec → Stage 2 Orthographic Turnaround Sheet for Director Approval → Stage 3 High-Craft Blender 5.3.1 GLB + PBR Look-Dev)*  
> **Owner:** Mars Surface Infrastructure & Heavy Equipment Modeler  
> **Applies Director First-Principles Mandate (`D-027`):** Rigid flat structural EV battery skateboards, ~0-volume buried avionics, flush corner ground-clearance HazCams, slim folding sensor stalks, NASA Glenn non-pneumatic titanium spring-mesh wheels, zenith Z-93 white thermal radiator plates, sealed PFPE-greased electromechanical actuators in PTFE bellows — **ZERO Earth truck cabs, ZERO fake engine hoods, ZERO diesel exhausts, ZERO wet hydraulic hoses, ZERO sci-fi chrome/neon!**  
> **Real-World Flight & Industry Lineage:** **ICON Project Olympus / Vulcan Mars** additive-construction gantry, **NASA MSFC/KSC** `2.45 GHz` microwave basalt sintering, **NASA JSC MMSEV (Space Exploration Vehicle)** pressurized cabin + rear **Z-2/xEMU suitports**, **Tesla** structural cell-to-pack battery slabs, **NASA Glenn / Goodyear** titanium spring-mesh tires, and **Apollo LRV / Astrolab FLEX** modular utility carriers.  
> **Sources Audited (Read-Only):** `docs/MANIFEST.csv`, `game/scripts/site/mars_surface_infra_builder.gd`, `game/scripts/site/wave2_construction_controller.gd`, `docs/science/UTILITY_LAYOUT_SANITY_PASS_PROPOSAL.md`.

---

## 0. Batch 2 Fleet Architecture & Meridian Commonality Rules

All three Batch 2 systems share Meridian Site Services' modular hardware ecosystem across Arcadia Planitia (`0.38 g`, `8.75 mbar CO₂`, `-63 °C` mean / `-105 °C` winter night, Paschen `<= 500 V DC`):

| Asset SKU | Ship # | Earth Mass | Primary Mission Role | Shared Meridian Interface |
|---|---:|---:|---|---|
| **`CON-PRT-01` + `CON-SINT-01`** | Ship 1 (`2031`) | `12,500 + 1,850` = **`14,350 kg`** | Autonomous 24/7 `30 mm` lavacrete wall printing (`H1–H6`), Project Olympus pad & foundation sintering, brick pressing | `1.75 m` mixer silo includes automated `500 V DC` dry-mate charge dock + low intake grate sized directly for **`CON-HAUL-01`'s `6,000 kg` skip**! |
| **`MOB-SEV-01`** | Ship 2 (`2033`) | **`6,200 kg`** | Pressurized `2-crew nom / 4-emerg` long-range Mars rover (`SEV-1`, `100 km` range, `14-sol` endurance) | Flat `120 kWh` structural EV battery skateboard + `6×` NASA Glenn Ti spring wheels + twin rear Z-2/xEMU suitports + `Rover_Charging_Bollard` `500 V DC` port. |
| **`MOB-CRT-01`** | Ship 2 (`2033`) | **`1,150 kg`** | Compact autonomous / EVA-guided utility tractor + modular flatbed sample/core-drill/COPV trailer | Scaled-down sibling of `CON-HAUL-01`'s flat EV skateboard + ISO twist-lock trailer deck hauling **either Kwame/Lukas's `2.0 m` core-drill rig OR Mateo's `200 bar` `N₂/Ar` COPV Swap Cradle (`ISRU-SWP-01`)** from Pad-Side Sabatier `(+100, +310)` back to H1! |

---

# ASSET 1: `CON-PRT-01` + `CON-SINT-01` — Lavacrete 3D-Printer Gantry System & Swappable Microwave Basalt-Sintering Head

## 1.1 Manifest, Mass Budget & Real Mars Engineering Rationale

- **Manifest SKUs:** `CON-PRT-01` (`12,500.0 kg`, Ship 1 Row 10) + `CON-SINT-01` (`1,850.0 kg`, Ship 1 Row 11) = **`14,350.0 kg`** total additive-construction suite (`53.4 kN` Mars weight).
- **Operational History & Live Role:** Printed the `36 m`-radius sintered **ICON Project Olympus Landing Pad**, sintered `2 ×` pressurized brick basement tunnels, printed Block 1 (`H1–H3`) shells (`2032–2035`), stows at `(-49.0, +16.5)` during Phases 0/1/3/4, and deploys onto Block 2 (`H4 → H5 → H6`) rails during **Phase 2 (`Sols 121–420`)** to print `30 mm`-ribbed lavacrete walls **directly around pre-placed titanium airlocks & steel door bucks**!
- **Why Open Al-7075/CFRP Pinned Space-Truss Gantry Beats Heavy Earth Crane Girders:**
  - Two pinned `10.2 m` modular triangular open space-truss sections assemble end-to-end on Mars to form a **`16.50 m`-gauge (`17.60 m` overall) portal bridge** spanning cleanly over a `10.80 m`-wide hab + `+Z` airlock vestibule, yet unpin in one shift back onto a `10.80 m × 2.45 m` ski transport sled (`Stowed_Lavacrete_3D_Gantry`)!
  - **Zero Hydraulic Cylinders / Zero Air-Cooled Motors:** X-rail bogies, Z-bridge trolley, and vertical telescoping print mast run on sealed harmonic-drive electric servo pinions inside PTFE dust wipers; `35 kWe` solid-state `2.45 GHz` microwave sintering head (`CON-SINT-01`) rejects magnetron waste heat straight to the sky via an integral **zenith-facing matte-white Z-93 thermal radiator panel**!
  - **Automated Closed-Loop Silo Refill (`CON-HAUL-01` Interface):** The `1.75 m`-diameter vertical basalt-binder mixer silo (`4.60 m` tall, wrapped in gold Kapton MLI + trace-heat jacket to prevent binder freezing at `-95 °C`) sits on the West rail end with a **low side-entry grizzly screen intake grate (`y = 1.15 m`) + spring-loaded `500 V DC` dry-mate charging cradle** — allowing `CON-HAUL-01` to dump its `6,000 kg` basalt skip and top off its structural battery autonomously 24/7!

### Mass Breakdown (`12,500 kg` `CON-PRT-01` + `1,850 kg` `CON-SINT-01` — Exact `MANIFEST.csv` Match!)
| Subsystem | SKU | Mass (kg) | Engineering Rationale |
|---|---|---:|---|
| `2 × 10.2 m` modular bolted triangular 7075-Al / CFRP bridge truss beams + titanium clevis pins | `CON-PRT-01` | `2,450` | High bending stiffness over `16.5 m` span at `< 1/3` the mass of solid steel I-beams; stows side-by-side on sled! |
| `2 ×` motorized A-frame rail bogie towers (`5.4 m` clear height) + `55 m` modular pinned steel rail segments (`2 × 27.4 m`) | `CON-PRT-01` | `4,200` | Precision geared rack-and-pinion drive eliminates rail slip in dusty `0.38 g`; laser rail-leveling feet. |
| Z-bridge rolling trolley + telescoping vertical print column + heated progressive-cavity extrusion nozzle + flexible trace-heated slurry hose + laser bead-profilometer QA | `CON-PRT-01` | `1,650` | Extrudes continuous `30 mm` high × `120 mm` wide basalt-lavacrete beads; ISO 3-point quick-coupler swaps to `CON-SINT-01`. |
| `1.75 m` heated MLI basalt-binder mixer silo (`4.6 m` tall) + dry-powder binder metering hopper + `CON-HAUL-01` intake grizzly grate & `500 V DC` auto-dock charger | `CON-PRT-01` | `2,650` | Mixes ~92% Arcadia basalt fines with ~8% `CON-BIND-03` binder continuously; feeds slurry up the portal mast. |
| Heavy `10.8 × 2.45 m` steel ski transport sled + zenith Z-93 power/control thermal radiator + `500 V DC` festoon cable drum | `CON-PRT-01` | `1,550` | Moves entire disassembled gantry between `H4 → H5 → H6` towed behind `CON-EXC-01` pair! |
| **`CON-PRT-01` Subtotal** | — | **`12,500`** | Exact `MANIFEST.csv` Row 10 match! |
| **`35 kWe` Solid-State `2.45 GHz` Microwave Basalt-Sintering Head** (downward gold-plated waveguide horn array, refractory skirt, RF choke rim, zenith Z-93 cooling radiator) | `CON-SINT-01` | `1,230` | Clips onto gantry ISO tool-coupler OR low-profile mobile sintering carriage (`wave2_construction_controller.gd` Phase 1) to vitrify foundation slabs & Olympus pad! |
| Automated Martian Basalt Brick Compaction Press Die Attachment (for circular tunnel arch bricks) | `CON-SINT-01` | `620` | Mounts beside mixer silo to press & microwave-sinter interlocking basalt bricks. |
| **`CON-SINT-01` Subtotal** | — | **`1,850`** | Exact `MANIFEST.csv` Row 11 match! |

## 1.2 Exact Bounding Box & Articulated GLB Rig (Synced to Codebase)

Synced directly to BOTH **`wave2_construction_controller.gd`** (L798–845, deployed on `H4 / H5 / H6`) AND **`mars_surface_infra_builder.gd`** (L1183–1254, stowed at `(-49.0, +16.5)`):

| Mode | Exact Envelope (`X × Y × Z`) | Codebase Reference |
|---|---|---|
| **Deployed Active Gantry (`CON-PRT-01`)** | Rails `27.40 m` (`X`) × `16.50 m` gauge (`z = -7.70 .. +8.80 m`) · Portal clear height **`5.40 m`** (`6.15 m` truss crown) · Silo at `(-13.70, 0, -6.00)` (`Ø 1.75 × 4.60 m`) | `wave2_construction_controller.gd` L803–844 (`rail_z_s = -7.7`, `rail_z_n = +8.8`, `portal_h = 5.4`) |
| **Swappable Microwave Head (`CON-SINT-01`)** | **`2.20 m × 1.15 m × 2.40 m`** (mounted on mobile slab bogie or gantry carriage; bottom RF choke skirt hovers `0.06 m` above basalt bed) | `wave2_construction_controller.gd` L786–796 (`2.2 × 1.48 × 2.6 m`) |
| **Stowed Yard Sled (`-49.0, +16.5`)** | Sled `2.45 m × 1.45 m × 11.10 m` (`2×` `10.2 m` stacked truss beams) + adjacent Mixer Silo (`+2.35, -1.60`) + Printhead Cradle (`+2.15, +2.45`) | `mars_surface_infra_builder.gd` L1197–1253 |

```text
CON_PRT_01_Root                       (Origin 0, 0, 0 — active Hab center on ground plane)
├── RailTrack_South                   (27.4 m pinned steel rail @ z = -7.70, y = 0.00..0.24)
├── RailTrack_North                   (27.4 m pinned steel rail @ z = +8.80, y = 0.00..0.24)
├── MixerSilo_Unit                    (Fixed @ -13.70, 0.00, -6.00: 1.75 m MLI silo, intake grizzly grate, CON-HAUL-01 500V charge dock)
└── GantryBridge_X                    (Translates X: -11.0 .. +11.0 m along rails!)
    ├── BogieTower_South / North      (Open A-frame Al/steel towers w/ motorized rail pinions & Z-93 power boxes)
    ├── PortalTruss_Main              (17.6 m pinned 7075-Al/CFRP open triangular lattice spanning z = -7.7 .. +8.8 @ y = 5.40..6.15)
    └── TrolleyCarriage_Z             (Translates Z: -5.1 .. +5.1 m along PortalTruss_Main!)
        └── TelescopingMast_Y         (Translates Y: wall_h + 0.18 m .. 5.10 m!)
            ├── ToolCoupler_ISO       (3-point rotary quick-coupler w/ slurry hose & 500V HVDC connector)
            ├── PrintNozzle_Head      (Active in Phase 2: heated extrusion nozzle, bead-shaping trowels, laser profilometer)
            └── MicrowaveSinter_Head  (CON-SINT-01 attachment: 2.45 GHz waveguide horn skirt, RF choke, zenith Z-93 radiator!)
```

## 1.3 Hard-Sci-Fi Material & Weathering Spec
- **Open Portal Trusses:** Bead-blasted anodized 7075-T6 aluminum chords (`#A0A6AC`, `metallic = 0.78`, `roughness = 0.38`) + matte dark carbon-fiber diagonal struts (`#24272B`, `roughness = 0.46`) + bright titanium clevis pins.
- **Rail Bogies, Trolley & Nozzle Guard:** Dark gunmetal structural steel (`#33373E`, `metallic = 0.64`, `roughness = 0.48`) with muted Meridian safety-ochre hazard trim (`#BD7D26`, `roughness = 0.54`) on bogie bumpers and pinch-points.
- **Heated Mixer Silo:** Crinkled gold/silver Kapton MLI thermal jacket (`#B88B36` / `#B5B9BE`) banded with aluminum retaining straps + heavy dry reddish-brown lavacrete dust & hardened mortar splatter around the intake grate and print nozzle tip!
- **Microwave Head (`CON-SINT-01`):** Matte-white Z-93 thermal radiator top lid, dark ceramic RF choke skirt, subtle dull brass/gold waveguide horn internals (ZERO fake glowing red sci-fi lasers — only faint warm orange incandescence on sintered basalt directly beneath when active!).
- **Stencils:** **`MERIDIAN // CON-PRT-01 · LAVACRETE GANTRY`** on bridge bogies; **`RF HAZARD 2.45 GHz — 35 kW`** on `CON-SINT-01`.

## 1.4 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA / ICON Project Olympus aerospace additive-construction engineering turnaround sheet of a Martian 3D-printing lavacrete portal gantry system ("CON-PRT-01") with its swappable microwave basalt-sintering head ("CON-SINT-01"), four clean views arranged neatly on a flat neutral mid-grey studio background (#808080): (1) Top-Left: exact orthographic Front view of the deployed portal gantry straddling its two ground rails (16.5 m wide gauge, 5.4 m clear portal height) with open aluminum-and-carbon-fiber triangular lattice bridge truss, twin A-frame motorized rail bogie legs, telescoping vertical printhead column, and the adjacent 4.6 m tall gold-MLI wrapped cylindrical basalt-binder mixer silo with low intake grate; (2) Top-Right: exact orthographic Left Side profile view showing the A-frame bogie, rolling Z-trolley, flexible trace-heated slurry umbilical hose, and mixer silo; (3) Bottom-Left: close-up detail orthographic view of the two interchangeable gantry tool heads side by side — the heated lavacrete extrusion nozzle with bead trowels and laser scanner, next to the 2.45 GHz microwave basalt-sintering head with a flat matte-white Z-93 top radiator panel and dark refractory RF choke skirt; (4) Bottom-Right: 3/4 hero perspective view of the deployed gantry printing ribbed Martian basalt-lavacrete walls. STRICTLY aerospace mass-optimized truss aesthetic — NO heavy Earth steel factory cranes, NO operator cab, NO diesel engine, NO wet hydraulic hoses, NO chrome, NO glowing neon lasers. Materials: bead-blasted anodized aluminum and matte dark carbon-fiber space trusses, gunmetal steel rail bogies, muted safety-ochre (#BD7D26) bumper accents, crinkled gold/silver Kapton MLI on the mixer silo, matte-white Z-93 thermal plates, fine reddish-brown Martian dust and dried basalt mortar splatter around lower rails and nozzle. Clean dark industrial stenciling "MERIDIAN // CON-PRT-01". Crisp technical illustration lighting, consistent accurate proportions across all four views.`

---

# ASSET 2: `MOB-SEV-01` — Pressurized Mars Surface Rover `SEV-1`

## 2.1 Manifest, Mass Budget & Real Mars Engineering Rationale

- **Manifest SKU:** `MOB-SEV-01` (`docs/MANIFEST.csv` Row 34 — Ship 2, `2033-10-24` arrival)
- **Earth Launch Mass:** **`6,200.0 kg`** (`6.20 t`) → Mars Surface Weight: **`23.06 kN` (`2,352 kgf`)**
- **Design Lineage:** Direct Mars-rated evolution of **NASA JSC's MMSEV (Multi-Mission Space Exploration Vehicle / Space Exploration Vehicle)** fused with a **flat rigid structural `120 kWh` EV battery skateboard** & **6× NASA Glenn/Goodyear non-pneumatic titanium spring-mesh wheels**!
- **Why ZERO Fake Truck Hood & Why Every Feature Earns Its Kilograms:**
  - **Flat Rigid Structural EV Battery Skateboard (`y ∈ [0.58, 0.88 m]`):** Just like `CON-HAUL-01`, `SEV-1`'s `120 kWh` thermal-managed Li-ion pack (supporting `100 km` sortie range / `14-sol` endurance) is a flat structural aluminum-lithium slab (`0.30 m` thick) with gold Kapton MLI underside protection and `0.58 m` boulder clearance — eliminating any fake front truck nose/engine compartment!
  - **6-Wheel Independent Active-Suspension Spring-Mesh Mobility (`360°` Crab & Kneel!):** Six `1.00 m`-diameter open-weave non-pneumatic titanium spring tires on independent steered rocker struts let `SEV-1` crab sideways into charging docks (`Rover_Charging_Bollard` at `(-21.0, +14.2)`), climb `25°` crater rims, and **kneel `-0.35 m`** at the rear so crew step directly onto the aft suitport platform without climbing ladders!
  - **Signature NASA MMSEV Forward-Canting Panoramic Cockpit Bubble:** The tapered carbon-composite cabin slopes **inward at the bottom** beneath multi-pane gold-UV-coated fused-silica pilot windows so seated drivers look **straight down past their boots at rocks right under the front wheels** — authentic astronaut terrain visibility!
  - **Signature Twin Rear NASA Z-2 / xEMU Suitports (`z = -2.15 m`):** Two angled aft bulkhead docking plates hold two EVA suits externally on the rear of the rover (`~20°` forward tilt for ergonomic rear-entry climb-in). Crew don suits straight from the pressurized cabin in `<10 min`, losing `<0.1 m³` of gas per EVA and keeping **99% of toxic perchlorate Martian regolith outside the living volume**!
  - **Zenith Z-93 Thermal Radiator Deck:** Rejects `~2.4 kWth` cabin ECLSS & traction-inverter heat to the cold Martian zenith through a flat matte-white Silver-Teflon/Z-93 roof plate (`3.4 m²`), eliminating Earth-style front grilles completely!

### Mass Breakdown (`6,200 kg` Total — Exact `MANIFEST.csv` Row 34 Match!)
| Subsystem | Mass (kg) | Engineering Rationale |
|---|---:|---|
| Flat rigid structural `120 kWh` heated Li-ion EV battery skateboard (`4.65 × 2.04 × 0.30 m`) + SiC inverters + gold MLI belly + port-side `500 V DC` dry-mate charge socket | `1,480` | Low-CG structural battery tub *is* the chassis; `100 km` Mars sortie range + 14-sol hotel reserve. |
| `6 ×` active-suspension articulated steering legs (`360°` steer + kneeling actuators in PTFE bellows) + `6 ×` `1.00 m` OD NASA Glenn Ti spring-mesh wheels w/ sealed in-wheel hub motors | `1,180` | Zero puncture risk, zero cold-rubber flat-spotting at `-105 °C`, true crab-steer & zero-turn. |
| Tapered pressurized carbon-composite cabin (`~70 kPa` / `34% O₂`) + Beta-cloth/Z-93 thermal micrometeoroid wrap + forward-canting gold-UV panoramic cockpit glazing + side circular viewports | `1,720` | Authentic NASA MMSEV tapered-nose geometry maximizes downward wheel visibility while minimizing pressurized shell mass. |
| Twin angled rear **NASA Z-2 / xEMU Suitport docking hatches**, dust-seal locking rings & fold-down aft step deck | `440` | Eliminates bulky traditional airlock volume & blocks perchlorate dust intrusion on multi-sol field traverses! |
| 14-sol Cabin ECLSS & Interior (compact 4BMS CO₂ scrubber, exterior-access O₂/N₂ COPVs, roof `3.4 m²` Z-93 ATCS radiator, 2 fold-down crew bunks, compact galley/waste unit, dual joystick helm) | `980` | Supports Kwame, Lukas, or Tessa on 2-week Arcadia field surveys (or 4 crew emergency shelter). |
| Slim folding stereo NavCam + LiDAR mast, `4×` flush lower skateboard corner HazCams, flat Ka-band roof patch, UHF whip, roof geological sample rack & removable exterior tool crates | `400` | Zero bulky sensor pods; crisp aerospace flight-hardware instrumentation. |
| **Total (`MOB-SEV-01`)** | **`6,200`** | Exact `6,200.0 kg` match to `docs/MANIFEST.csv` Row 34! |

## 2.2 Exact Bounding Box & Articulated GLB Rig (Synced to Codebase)

Synced directly to `mars_surface_infra_builder.gd` (L1261–1366, parked on North Street at `(-17.5, +16.0)` beside `Rover_Charging_Bollard (-21.0, +14.2)`, collider `Vector3(3.02, 3.05, 5.15)`):

| Dimension | Exact Target (m) | Codebase Reference | Notes |
|---|---:|---|---|
| **Overall Length (`Z`)** | **`5.15 m`** (`z ∈ [-2.55, +2.60]`) | `mars_surface_infra_builder.gd` L1348 (`5.15 m`) | Forward bumper/cockpit nose `+2.60 m` to aft suitport step deck `-2.55 m`. |
| **Overall Width (`X`)** | **`3.00 m`** (`x ∈ [-1.50, +1.50]`) | L1286 (`x = ±1.28, w = 0.42 → ±1.49 m`) | Cabin width `2.42 m`; 6 spring-mesh wheels protrude slightly outside cabin flanks for wide roll stance (`h_CG ≈ 1.15 m` → `52°` static roll stability!). |
| **Cabin Roof Height (`Y`)** | **`2.96 m`** (`3.05 m` w/ roof crates) | L1299–1338 (`2.76–3.06 m`) | Stereo NavCam/LiDAR mast tip at **`3.66 m`** deployed (`3.02 m` folded). |
| **Wheel Contact & Clearance** | **`6 ×` `OD 1.00 m × W 0.42 m`** (`r = 0.50 m`); **`0.58 m`** belly clearance | L1284–1288 (`z = -1.62, +0.05, +1.68`, `x = ±1.28`) | All 6 titanium mesh wheels strictly flush at **`y = 0.000 m`**! |

```text
MOB_SEV_01_Root                       (Origin 0, 0, 0 — ground plane center, +Z forward cockpit, -Z aft suitports)
├── EV_Skateboard_Chassis             (Flat 4.65x2.04x0.30 m 120 kWh structural battery pack @ y=0.58..0.88, gold MLI belly, 4x corner HazCams, port 500V charge socket)
│   ├── SuspArm_FL / FR / ML / MR / RL / RR  (6x independent active rocker arms w/ kneeling pitch)
│   │   └── WheelSteer_FL..RR         (6x 360° steering knuckles @ x=±1.28, z=+1.68/+0.05/-1.62)
│   │       └── SpringWheel_FL..RR    (OD 1.00 m x W 0.42 m NASA Glenn Ti mesh wheels, flush y=0.000)
│   └── Pressurized_Cabin_Hull        (Mounted atop skateboard @ y=0.92..2.84: tapered MMSEV shell, panoramic gold-UV canopy, side viewports, roof Z-93 radiator + Ka patch)
│       ├── SuitportHatch_Port        (Pivot: +0.58, 1.82, -2.18 — angled aft Z-2/xEMU suitport docking plate + lock bar)
│       ├── SuitportHatch_Stbd        (Pivot: -0.58, 1.82, -2.18 — mirror)
│       ├── AftStepDeck_Pivot         (Pivot: 0.00, 0.84, -2.20 — folds down for EVA suitport access)
│       └── NavMast_Pivot             (Pivot: +0.62, 2.86, +1.05 — slim folding stereo NavCam + LiDAR mast)
```

## 2.3 Hard-Sci-Fi Material & Weathering Spec
- **Pressurized Cabin Thermal Shell:** Matte slightly dusty off-white Beta-cloth / Z-93 ceramic paint (`#DFDDD7`, `metallic = 0.0`, `roughness = 0.70`) with subtle stitched thermal blanket panel seams, dark anodized titanium beltline rail (`#33373E`), and a narrow muted Meridian safety-ochre accent band (`#BD7D26`).
- **Panoramic Cockpit Canopy & Side Viewports:** Dark gold-tinted UV-reflective aerospace fused-silica glass (`#382D18`, `metallic = 0.68`, `roughness = 0.08`) framed by slim bead-blasted gunmetal mullions (`#2E3238`).
- **Flat Structural EV Battery Skateboard & Wheel Suspension:** Dark bead-blasted gunmetal aluminum-titanium (`#32363C`, `metallic = 0.62`, `roughness = 0.48`), crinkled gold Kapton MLI belly shield, dark PTFE dust bellows at all 6 suspension pivots, and brushed titanium open-weave spring-mesh wheels (`#565B63`) heavily dusted in reddish-brown Arcadia basalt fines along lower treads and fenders!
- **Twin Rear Suitports:** Matte off-white & brushed aluminum elliptical docking shrouds with weathered safety-ochre grab handles, pressure-equalization gauges, and unmistakable dust-ring patina around the seal flange.
- **Stencils:** Crisp dark aerospace markings on cabin flanks: **`MERIDIAN // SEV-1`** · **`ARCADIA EXPLORATION · 70 kPa / 120 kWh`** and **`SUITPORT 1 / SUITPORT 2 — VERIFY LATCH`** on the aft bulkhead!

## 2.4 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA JSC MMSEV (Space Exploration Vehicle) aerospace engineering turnaround sheet of a pressurized 6-wheel Martian surface exploration rover ("SEV-1 / MOB-SEV-01"), four clean views neatly arranged on a flat neutral mid-grey studio background (#808080): exact orthographic Front view, exact orthographic Left Side profile view, exact orthographic Rear view, and a 3/4 front-left hero perspective view. STRICTLY authentic NASA MMSEV pressurized rover + flat Tesla-style structural EV battery skateboard silhouette — NO Earth pickup truck hood, NO camper van nose, NO radiator grille, NO rubber pneumatic tires, NO chrome, NO glowing neon. Proportions: 5.15 m long, 3.00 m wide, 2.96 m roof height (3.66 m at slim sensor mast). The lower chassis is a clean razor-flat 0.30 m-thick rigid structural 120 kWh lithium-ion battery skateboard in dark gunmetal titanium (#32363C) with 0.58 m ground clearance, gold Kapton MLI belly shield, 4 tiny flush corner ground-clearance cameras, and 6 independently steered articulated rocker-arm suspension legs (dark grey pleated dust bellows) carrying 6 large 1.0 m-diameter open-weave non-pneumatic titanium spring-mesh wheels (NASA Glenn spring-tire style). Mounted cleanly atop the skateboard is a tapered composite pressurized cabin wrapped in matte off-white thermal blankets (#DFDDD7) with a muted safety-ochre beltline stripe (#BD7D26), circular side viewports, a signature NASA MMSEV forward-canting downward-sloped panoramic cockpit canopy with dark gold-tinted UV glass and thin dark mullions (giving clear view straight down to front wheels), a flat matte-white Z-93 thermal radiator plate and low Ka-band patch on the roof, a slender front-right folding stereo NavCam/LiDAR mast, and TWO prominent angled NASA Z-2 rear EVA suitport docking hatches on the flat aft bulkhead above a fold-down step deck (visible clearly in the Rear and Side views!). Realistic fine reddish-brown Arcadia Mars dust weathering across lower spring wheels, fenders, and lower skirt, clean dark stenciling "MERIDIAN // SEV-1", crisp aerospace technical illustration lighting, consistent accurate proportions across all four views.`

---

# ASSET 3: `MOB-CRT-01` — Compact Modular EV Utility Tractor & Sample / Core-Drill / COPV Trailer

## 3.1 Manifest, Mass Budget & Real Mars Engineering Rationale

- **Manifest SKU:** `MOB-CRT-01` (`docs/MANIFEST.csv` Row 36 — Ship 2, `2033-10-24` arrival)
- **Earth Launch Mass:** **`1,150.0 kg`** (`1.15 t`) → Mars Surface Weight: **`4.28 kN` (`436 kgf`)**
- **Design Lineage:** Scaled-down sibling of **Meridian's flat EV skateboard (`CON-HAUL-01`)** towing a **NASA Apollo-LRV / modular tubular space-frame flatbed trailer**.
- **First-Principles Function Merge (Why One Modular Cart + Trailer Beats 3 Single-Purpose Carts!):**
  - Instead of a bulky Earth golf-cart body or an unpowered dead trailer that always ties up `SEV-1`, `MOB-CRT-01` splits into a **compact `610 kg` self-propelled flat EV utility skateboard tractor** (`0.20 m`-thick `18 kWh` structural battery slab, `4×` `0.68 m` Ti spring-mesh wheels, folding minimalist EVA standing tiller / joypad bar — **NO windshield, NO plastic body panels, NO fake engine bay!** — capable of both **suited-EVA riding** AND **autonomous follow-me / waypoint runs!**) towing a **`290 kg` open tubular aluminum flatbed trailer** with standard **4-corner Meridian ISO twist-lock pockets**!
  - **Two High-Value Outpost Roles on One `290 kg` Trailer:**
    1. **Field Science / Core-Drill Mode (Kwame & Lukas):** Carries a quick-clamp **`2.0 m` collapsible rotary geological core-drill rig** (`250 kg` kit), `4×` sealed stainless vacuum core-sample tubes in an insulated rack, and `2×` sample crates for shallow Arcadia basalt & glacial ice coring!
    2. **Weekly Pad-Side Buffer-Gas Logistics Mode (Mateo):** Unlatches the core-drill pallet in 60 seconds and twist-locks straight onto our **`200 bar` `N₂/Ar` COPV Buffer-Gas Swap Cradle (`ISRU-SWP-01`, `2.25 × 1.35 m`!)**, running autonomously or EVA-escorted to Pad-Side Sabatier `(+100, +310)` and back to H1 West `(-45.5, +0.8)` (`~350 m` each way) to replenish the outpost's `3–4 kg/sol` airlock/leak breathing gas!

### Mass Breakdown (`1,150 kg` Total — Exact `MANIFEST.csv` Row 36 Match!)
| Subsystem | Mass (kg) | Engineering Rationale |
|---|---:|---|
| **Unit A — Compact Structural EV Utility Tractor Skateboard** (`2.15 × 1.56 × 0.20 m` rigid `18 kWh` heated battery slab, `4×` `0.68 m` Ti spring-mesh wheels w/ sealed in-wheel hub motors & 4-wheel steer, folding skeletal EVA standing platform + gloved joystick tiller, `4×` flush corner HazCams, slim folding LiDAR/NavCam pole, `500 V DC` dry-mate charge socket) | `610` | Shared battery-brick & hub-motor spares with `CON-HAUL-01`; zero wasted cab mass; drives autonomously or with a suited astronaut standing on the fold-out platform! |
| **Unit B — Lightweight Tubular Modular Flatbed Trailer** (`2.55 × 1.56 m` open 6061-T6 aluminum space-frame deck, `4×` `0.68 m` Ti spring-mesh wheels on walking-beam axles, `4×` ISO twist-lock corner pockets sized for BOTH core-drill pallet AND `2.25 × 1.35 m` `ISRU-SWP-01` COPV cradle, A-frame pintle hitch + drop jack foot) | `290` | Ultra-light aerospace frame easily handles `~1,200 kg` Mars cargo (`4.5 kN` weight in `0.38 g`). |
| **Quick-Lock Geological Core-Drill & Sample Kit** (collapsible `2.0 m` rotary core-drill mast w/ electric auger motor, `4×` sealed stainless core tubes in insulated rack, `2×` ruggedized sample crates) | `250` | Supports Kwame's basalt petrology & Lukas's shallow ice-table coring without tying up the heavy `Ice_Rodwell_Drill_Rig`! |
| **Total (`MOB-CRT-01`)** | **`1,150`** | Exact `1,150.0 kg` match to `docs/MANIFEST.csv` Row 36! |

## 3.2 Exact Bounding Box & Articulated GLB Rig (Synced to Codebase)

Synced directly to `mars_surface_infra_builder.gd` (L1373–1414, parked on North Street at `(+15.5, +16.0)`, wheel `r = 0.34 m`, deck `y = 0.56 m`, trailer `W = 1.56 m × L = 2.55 m`):

| Unit | Exact Envelope (`L × W × H`) | Notes |
|---|---|---|
| **Unit A — EV Utility Tractor Skateboard** | **`2.15 m L × 1.56 m W × 0.54 m deck`** (`1.42 m` at unfolded EVA tiller / slim LiDAR pole) | Razor-flat `0.20 m` battery slab (`y ∈ [0.34, 0.54 m]`), `0.34 m` boulder clearance; `4×` `OD 0.68 m` Ti mesh wheels flush at **`y = 0.000 m`**. |
| **Unit B — Modular Flatbed Trailer** | **`2.55 m L × 1.56 m W × 0.56 m deck`** (`3.35 m` incl. A-frame hitch tongue; `1.18 m` w/ crates/core tubes, `2.35 m` w/ core-drill mast erected!) | Matches existing `mars_surface_infra_builder.gd` trailer collider (`1.85 × 1.25 × 2.75 m`) and accommodates `ISRU-SWP-01` (`2.25 × 1.35 m`) inside its ISO twist-locks! |
| **Coupled Train Length** | **`5.35 m`** overall (cleanly parks in `(+15.5, +16.0)` apron slot with `> 6 m` clearance to Block 1 & Block 2!) | Unhitches cleanly so trailer can park at H1 COPV dock or field site while tractor runs other chores. |

```text
MOB_CRT_01_Root                       (Origin 0, 0, 0 — ground plane center, +Z forward)
├── Tractor_EV_Skateboard             (Compact 2.15x1.22x0.20 m structural battery slab @ y=0.34..0.54, 4x flush corner HazCams, side 500V charge port)
│   ├── TractorWheel_FL / FR / RL / RR (4x steered 0.68 m OD Ti spring-mesh wheels @ x=±0.66, z=±0.76, flush y=0.000)
│   ├── EVA_Tiller_Pivot              (Fold-up tubular standing platform + gloved joystick console bar)
│   └── LiDAR_Pole_Pivot              (Slim folding CFRP autonomy mast w/ compact LiDAR + amber beacon)
└── Trailer_Hitch_Yaw                 (Pivot: 0.00, 0.42, -1.18 — articulated pintle yaw/pitch joint!)
    └── Trailer_Flatbed_Frame         (Open 2.55x1.56 m 6061-Al deck @ y=0.56 w/ 4x ISO twist-locks, side tie-down rails, drop jack)
        ├── TrailerWheel_FL/FR/RL/RR  (4x 0.68 m OD Ti mesh wheels on walking-beam axles, flush y=0.000)
        ├── Payload_CoreDrill_Kit     (Swappable module A: folding 2.0 m rotary core-drill mast, 4x stainless core tubes, 2x sample crates)
        └── Payload_COPV_Cradle_Socket (Empty ISO lock socket for swapping in ISRU-SWP-01 200 bar N2/Ar COPV cradle!)
```

## 3.3 Hard-Sci-Fi Material & Weathering Spec
- **Tractor Structural Battery Slab & Trailer Rails:** Dark bead-blasted gunmetal aluminum (`#32363C`, `metallic = 0.62`, `roughness = 0.48`) paired with bare anodized 6061-T6 tubular aluminum trailer railings (`#A2A8AE`, `metallic = 0.78`, `roughness = 0.36`) and gold Kapton MLI battery underside.
- **Open-Weave Titanium Spring-Mesh Wheels:** Dark brushed titanium wire mesh (`#52565E`) dusted heavily with Arcadia iron-oxide regolith along outer treads.
- **Core-Drill Rig & Sample Crates:** Brushed stainless-steel rotary drill stem and `4×` vacuum core-sample tubes (`#B8BDC4`, `metallic = 0.88`, `roughness = 0.28`), weathered muted safety-ochre drill gearbox & sample crate (`#BD7D26`), white Z-93 insulated cold-sample box.
- **Stencils:** **`MERIDIAN // CART-01`** · **`18 kWh EV UTILITY · FOLLOW-ME / EVA`** on tractor flank; **`ISO PAYLOAD DECK — CORE DRILL / COPV`** on trailer frame rail.

## 3.4 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA Apollo-LRV / Astrolab FLEX aerospace engineering turnaround sheet of an unpressurized Martian compact EV utility skateboard tractor towing a modular flatbed sample and core-drill trailer ("MOB-CRT-01"), four clean views arranged neatly on a flat neutral mid-grey studio background (#808080): exact orthographic Front view, exact orthographic Left Side profile view (showing the compact tractor hitched to the modular trailer), exact orthographic Rear view, and a 3/4 front-left hero perspective view. STRICTLY minimalist extraterrestrial EV skateboard + open aerospace frame aesthetic — NO Earth golf-cart body, NO plastic fenders/hood, NO windshield, NO truck cab, NO pneumatic rubber tires, NO chrome, NO glowing neon. Proportions: coupled length 5.35 m, width 1.56 m, flat deck height 0.54 m. Front unit is an ultra-thin 2.15 m-long, 0.20 m-thick rigid structural 18 kWh lithium-ion battery skateboard in dark gunmetal anodized aluminum (#32363C) with 0.34 m ground clearance, gold Kapton MLI underbelly, 4 tiny flush corner ground-clearance cameras, a slender folding carbon-fiber LiDAR/NavCam pole, a minimalist skeletal fold-up tubular EVA standing platform with a gloved joystick tiller bar (for either suited astronaut riding or autonomous follow-me), riding on 4 open-weave 0.68 m-diameter titanium spring-mesh wheels. Hitched behind via a slim steel A-frame tow tongue is a lightweight open tubular anodized-aluminum 4-wheel flatbed trailer (2.55 m long, matching 0.68 m titanium spring-mesh wheels, 4 visible aerospace ISO corner twist-locks designed to swap between science gear and gas-bottle cradles) carrying a compact folded/erectable 2.0 m stainless rotary geological core-drill rig, 4 horizontal stainless steel core sample tubes in a rack, a muted safety-ochre (#BD7D26) equipment crate, and a matte-white insulated sample box. Fine reddish-brown Mars dust weathering across lower spring wheels and axles, clean dark stenciling "MERIDIAN // CART-01", crisp technical illustration lighting, consistent accurate proportions across all four views.`

---

## 4. Batch 2 Stage 1 → Stage 2 Readiness Matrix

| Asset SKU | Ship # | Earth Mass | Envelope (`L × W × H`) | Key Animated Pivots | Stage 2 Prompt |
|---|---:|---:|---|---|---|
| **`CON-PRT-01` + `CON-SINT-01`** | Ship 1 (`2031`) | `12,500 + 1,850` = `14,350 kg` | Deployed `27.4 m` rails × `16.5 m` gauge × `6.15 m` H (Stowed sled `11.1 × 2.45 × 1.45 m`) | `GantryBridge_X`, `TrolleyCarriage_Z`, `TelescopingMast_Y`, swappable `PrintNozzle_Head` / `MicrowaveSinter_Head` | Ready (§1.4) |
| **`MOB-SEV-01`** | Ship 2 (`2033`) | `6,200 kg` | `5.15 × 3.00 × 2.96 m` roof (`3.66 m` mast) | `6×` `SuspArm` (kneel) + `WheelSteer` (`360°`), `SuitportHatch_Port/Stbd`, `AftStepDeck_Pivot`, `NavMast_Pivot` | Ready (§2.4) |
| **`MOB-CRT-01`** | Ship 2 (`2033`) | `1,150 kg` | Tractor `2.15 × 1.56 × 0.54 m` + Trailer `2.55 × 1.56 × 0.56 m` (`5.35 m` coupled) | `4×` `TractorWheel` steer, `EVA_Tiller_Pivot`, `Trailer_Hitch_Yaw`, swappable `Payload_CoreDrill_Kit` / `COPV_Cradle_Socket` | Ready (§3.4) |

*Awaiting Director Samuel sign-off on Batch 2 Stage 1 Specs to fire Stage 2 Orthographic Turnaround Sheets via `image-generator`!*
