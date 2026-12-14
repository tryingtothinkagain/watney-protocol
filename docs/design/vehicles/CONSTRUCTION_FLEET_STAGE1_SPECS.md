# Stage 1 Mechanical Engineering & Visual Reference Specs (Rev 2.0 — First-Principles Extraterrestrial Redesign)

> **Pipeline Stage:** **Stage 1 — Engineering & Visual Spec (Rev 2.0)** *(3-Stage Asset Creation Pipeline: Stage 1 Spec → Stage 2 Orthographic Turnaround Sheet for Director Approval → Stage 3 High-Craft Blender 5.3.1 GLB + PBR Look-Dev)*  
> **Owner:** Mars Surface Infrastructure & Heavy Equipment Modeler  
> **Supersedes:** Rev 1.0 (retired after Director Samuel's first-principles critique: eliminated Earth Caterpillar/dump-truck/tower-crane clichés, oversized fake bodies, non-overlapping drum teeth, single-sided drum contradiction, and tip-prone upright crane wheelbase).  
> **Real-World Flight Heritage Referenced:** NASA KSC Swamp Works **RASSOR 2.0 / IPEx**, NASA JSC **Chariot** & **Astrolab FLEX** structural EV skateboards, **Tesla** rigid cell-to-pack structural battery slabs, **NASA Glenn / Goodyear** non-pneumatic titanium spring-mesh tires, and **NASA Langley (LaRC) LSMS** *(Lightweight Surface Manipulation System)* folding truss crane.  
> **Sources Audited:** `docs/MANIFEST.csv`, `docs/design/HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md` (Rev 2.1), `game/scripts/site/mars_surface_infra_builder.gd`, `game/scripts/site/wave2_construction_controller.gd`.

---

## 0. First-Principles Systems Architecture: Function → Merge / Split Matrix

### 0.1 Why Extraterrestrial Construction Robots Look Nothing Like Earth Construction Equipment
1. **Electronics take ~0 volume.** A radiation-hardened flight computer, dual SiC traction inverters, and local RF teleop transceiver fit inside a `0.40 × 0.30 × 0.12 m` sealed Warm Electronics Box (WEB). There is **no cab, no driver seat, no diesel engine block, no radiator hood, no transmission tunnel, and no air-intake grille**.
2. **The battery pack *IS* the chassis.** Just like a Tesla structural cell-to-pack skateboard or Astrolab FLEX, rigid heated lithium-ion battery modules sit flat inside an armored aluminum/titanium sandwich slab (`0.26–0.42 m` thick), placing the center of gravity barely above wheel-hub height and leaving **100% of the top deck free for functional hardware**.
3. **Sensors are tiny & distributed.** No giant armored "sensor heads" or fake noses — just **4 flush recessed corner HazCams** embedded straight into the structural slab corners for rock/trench ground clearance, plus **1 slender folding carbon-fiber mast** with a compact stereo NavCam + solid-state LiDAR puck.
4. **Arcadia Planitia Physics (`0.38 g`, `6.5–8.5 mbar CO₂`, `-63 °C` mean / `-105 °C` night, Paschen `<= 500 V DC`):**
   - **No forced-air cooling:** Flat zenith-facing matte-white Z-93 thermal radiator top plates + Kapton MLI belly wrap.
   - **No wet hydraulic hoses:** All joints use sealed electromechanical harmonic/planetary drives & ball-screw actuators lubricated with vacuum-rated PFPE grease (*Braycote 601EF*) inside PTFE dust bellows.
   - **No Earth rubber pneumatics or high-maintenance tank tracks where titanium spring-mesh wheels win:** Open-weave non-pneumatic titanium spring tires (NASA Glenn / Venturi / FLEX) cannot puncture, never freeze stiff at `-105 °C`, shed basalt dust cleanly, and enable 4-wheel independent crab-steer / zero-turn!

### 0.2 Arcadia Planitia Functional Decomposition — What Merges vs. What Stays Separate

| Required Outpost Surface Function | Real Mars Physics Constraint | Pure Bulldozer? | Merge or Keep Separate? | Assigned Vehicle |
|---|---|---|---|---|
| **1. Deep Basement Pit Excavation (`H1–H6`, `-2.9 m`), FSP Pits & Borrow Mining** | In `0.38 g`, traction drawbar force $F_d = \mu m g_{\text{Mars}}$ is `62%` lower than on Earth. A bulldozer blade pushing compacted Arcadia basalt duricrust demands `>20 t` of dead mass just to avoid wheelspin! | **NO.** High reaction force breaks `0.38 g` traction physics. | **KEEP SPECIALIZED.** Counter-rotating opposing bucket drums cancel horizontal cutting force internally ($F_{\text{front}} + F_{\text{rear}} = 0$), enabling a lean vehicle to excavate hard regolith continuously. | **`CON-EXC-01`** *(Symmetrical Dual-End RASSOR/IPEx)* |
| **2. Pad Grading, Berm Shaping & Short-Haul Regolith Transfer** | Needs modest blade push + regolith dumping. | **MERGED into `CON-EXC-01`!** | **MERGE:** `CON-EXC-01`'s hollow drums *already* store `~1,050 kg` regolith (no separate rear dump bin needed!), and a quick-attach front **LANCE-style grading blade** uses full regolith inside the rear drum as **free ISRU traction ballast**! | **`CON-EXC-01`** *(Drums = internal hoppers + clip-on blade)* |
| **3. High-Volume 24/7 Bulk Regolith Haulage (`~1,400 t` Borrow Pile ↔ Gantry Silo)** | `~1,170` round trips over 300 sols while excavator stays digging at the face. | No | **KEEP SEPARATE FROM EXCAVATOR — MERGE WITH SITE UTILITY CARRIER!** A flat structural EV skateboard (`CON-HAUL-01`) hauls a quick-lock `1.5 t` basalt skip during printing, then drops the skip in 60 s to haul airlocks, binder totes, COPVs, or transport folded `CON-ROOF-01`! | **`CON-HAUL-01`** *(Modular EV Skateboard + Quick-Lock Skip)* |
| **4. Precision `800 kg` (`303 kgf`) Vaulted Roof-Panel Hoisting (`9.0 m` reach, `7.6 m` lift)** | Requires wide outrigger footprint (`4.2 × 4.2 m`) + `1,600 kg` low ground-level ISRU ballast + long light truss boom — fundamentally incompatible with a nimble daily hauler or excavator. | No | **KEEP SEPARATE AS FOLDING ATTACHABLE/TOWABLE CRANE.** Folds completely flat (`H = 1.44 m`) for ultra-stable low-CG transit (or rides piggyback on `CON-HAUL-01`'s skateboard deck!). | **`CON-ROOF-01`** *(NASA LaRC LSMS Folding Truss Crane)* |

---

# VEHICLE 1: `CON-EXC-01` — Symmetrical Dual-End RASSOR / IPEx Regolith Excavator

## 1.1 Manifest, Mass Budget & Real Mars Engineering Rationale

- **Manifest SKU:** `CON-EXC-01` (`docs/MANIFEST.csv` Row 9 — Ship 1, `2031-10-22` arrival)
- **Design Lineage:** Direct heavy-outpost evolution of **NASA KSC Swamp Works RASSOR 2.0** & **NASA IPEx (ISRU Pilot Excavator)**.
- **Earth Launch Mass (Rev 2.0 First-Principles Estimate):** **`2,850 kg` dry vehicle** (`10.6 kN` Mars weight empty; **`14.5 kN`** with `1,050 kg` regolith retained inside both drums!)  
  *(Manifest Audit Note: Current `docs/MANIFEST.csv` Row 9 carries an `8,400 kg` conservative Earth-excavator placeholder on Ship 1. Killing the giant fake hull and redundant dump bin frees **`~5,550 kg`** of Ship 1 launch mass — enough to either bank real margin or manifest a **matched redundant pair (`2 × 2,850 kg = 5,700 kg`) + spares** during a future manifest pass. No CSV edit made in Stage 1.)*
- **Why No Rear Dump Bin & No Giant Hull:**
  - In NASA KSC RASSOR/IPEx, **the hollow drums themselves ARE the hoppers**. Internal spiral auger baffles pull scooped regolith into the drum cavity during forward digging rotation; driving to `CON-HAUL-01`'s skip (or berm crest) and **reversing drum spin** pours regolith cleanly out of the scoop slots!
  - Eliminating the redundant rear hopper box allows **identical opposing counter-rotating bucket drums on BOTH ends (`+Z` Front AND `-Z` Rear)** on symmetrical dual-pivoting articulated arms!
  - **Zero-Reaction Digging Physics:** During excavation, the front drum spins bottom-rearward (`+X` torque) while the rear drum spins bottom-forward (`-X` torque). Horizontal soil-cutting forces cancel cleanly across the central structural battery slab ($F_{z,\text{front}} + F_{z,\text{rear}} = 0$), so a lean `2.85 t` robot chews cleanly through compacted Arcadia duricrust in `0.38 g` without wheelspin!
  - **Grading Blade Mode:** Clipping an `85 kg` lightweight titanium **NASA LANCE-class grading blade** onto the front arm clevises while keeping the rear drum full of `~525 kg` local basalt regolith gives instant free ISRU traction ballast for leveling pad subgrades!

### Mass Breakdown (`2,850 kg` Dry Vehicle)
| Subsystem | Mass (kg) | Engineering Rationale |
|---|---:|---|
| Central **flat structural Li-ion battery-pack skateboard** (`95 kWh`, heated 400 V DC cell-to-pack slab, `H = 0.42 m`, zenith Z-93 radiator top plate, gold Kapton MLI underside, tiny sealed avionics slice) | `1,120` | Rigid aluminum-lithium structural battery tub *is* the chassis — zero wasted volume, ultra-low CG (`y = 0.56 m`). |
| **4× independent articulated non-pneumatic titanium spring-mesh wheels** (`OD = 0.92 m`, `W = 0.38 m`, sealed in-wheel harmonic hub motors, zero-turn / crab-steer) | `580` | Replaces fragile tank tracks; open spring-mesh clears pebbles, never freezes at `-105 °C`, and provides `0.36 m` clean underbelly clearance. |
| **Symmetrical Front & Rear Articulated Dual-Arm Assemblies** (`2×` twin box-truss aluminum arms + sealed harmonic shoulder drives with PTFE bellows) | `440` | Independent ±90° arm pitch lets the excavator dig deep trenches, lift drums high (`y = 1.65 m`) to reverse-dump straight into `CON-HAUL-01`'s skip, or even self-right if flipped on a crater slope! |
| **2× Full-Width Outboard-Driven Hollow RASSOR Bucket Drums** (`W = 2.24 m, OD = 0.86 m`, internal spiral retention baffles, staggered overlapping carbide-tipped scoop slots) | `540` | Outboard end-drives eliminate any unexcavated center shaft gap; holds `~525 kg` regolith per drum (`~1,050 kg` total!). |
| Distributed micro-sensors (`4×` flush corner HazCams, `1×` slender collapsible CFRP stereo NavCam/LiDAR stalk, UHF/S-band patch antennas, `2×` low-profile amber LED strobes, flush side `500 V DC` dry-mate charge port) | `85` | Electronics & optics occupy `< 2%` of vehicle silhouette. |
| Quick-attach front LANCE titanium grading blade (stowed at yard when excavating) | `85` | Merges pad grading / berm dressing without a separate bulldozer! |
| **Total Dry Vehicle** | **`2,850`** | Lean, authentic NASA flight-robotics mass! |

## 1.2 Engineering Fix for Director's Red-Line Critique: `126%` Overlapping Scoop Blade Geometry

In Rev 1.0's sketch, narrow spaced teeth left continuous unexcavated longitudinal corridors (Director's red lines in `media_1797278451850_a766cc3b.png`), causing the drum shell to ride up on uncut basalt ridges and stall. **Rev 2.0 eliminates ALL gaps mathematically:**

1. **Zero Center-Hub Gap:** Each `2.24 m` drum is a **single continuous outboard-driven hollow cylinder** supported from the left and right articulated arm clevises (`x = ±1.18 m`) — zero center gearbox dividing the cutting face!
2. **Wide Staggered Overlapping Hooded Scoop Slots (6 Helical Phases @ `60°`):**
   - **Active Drum Face Width:** `2,240 mm` (`x ∈ [-1,120, +1,120 mm]`), Shell OD `860 mm` (`r = 430 mm`).
   - **Odd Phases (`0°, 120°, 240°` — 4 wide curved scoop blades/slots per row):** Each blade is **`340 mm` wide** (`0.34 m`), centered at `x = -840, -280, +280, +840 mm` → cutting bands `[-1010..-670]`, `[-450..-110]`, `[+110..+450]`, `[+670..+1010]`.
   - **Even Phases (`60°, 180°, 300°` — 5 staggered wide curved scoop blades/slots per row):** Inner 3 blades **`340 mm` wide** at `x = -560, 0, +560 mm` → `[-730..-390]`, `[-170..+170]`, `[+390..+730]`; outer 2 flush end-cutters **`260 mm` wide** covering `[-1120..-860]` and `[+860..+1120]`.
   - **Verified Lateral Overlap Proof:**
     - Outer seam (`±860..±1010 mm`): **`150 mm` overlap** (`44%` of blade width!)
     - Every interior seam (`±670..±730`, `±390..±450`, `±110..±170 mm`): **`60 mm` overlap** (`18%` of blade width!)
     - Cumulative swept width per `120°` rotation: `2,820 mm / 2,240 mm =` **`125.9%` coverage — ZERO unexcavated ridges anywhere across the full `2.24 m` cut!**
   - **Blade Profile:** Low-drag curved tungsten-carbide cutting lips (`35 mm` radial protrusion) opening directly into recessed intake slots through the drum wall — NOT skinny vertical pegs!

## 1.3 Exact Bounding Box & Articulated GLB Rig (Synced to Codebase)

Synced directly to `mars_surface_infra_builder.gd` (stowed at `(-47.0, -19.5)`) and `wave2_construction_controller.gd` (active borrow pile `(-48.0, +22.5)` & Block 2 pit edges):

| Dimension | Exact Target (m) | Notes |
|---|---:|---|
| **Overall Length (`Z`, neutral dig/travel)** | **`4.50 m`** (`z ∈ [-2.25, +2.25]`) | **100% Fore-Aft Symmetrical!** Central battery slab `L = 2.00 m`; front/rear drums centered at `z = ±1.80 m` (`OD = 0.86 m` → tips at `±2.23 m`). |
| **Overall Width (`X`)** | **`2.52 m`** (`x ∈ [-1.26, +1.26]`) | Drums `2.24 m` wide; outboard arm cheeks at `x = ±1.20 m`; titanium spring wheels centered at `x = ±1.06 m` (`W = 0.38 m` → outer edge `±1.25 m`). |
| **Structural Chassis Height (`Y`)** | **`0.78 m`** (`y ∈ [0.36, 0.78 m]`) | Ultra-flat **`0.42 m`-thick** battery skateboard slab with `0.36 m` ground clearance! Zero fake upper body! |
| **Collapsible Sensor Stalk Top (`Y`)** | **`1.85 m`** deployed (`0.96 m` folded) | Slim `45 mm` CFRP tube on port-mid edge `(x = +0.58, z = +0.25)` with compact white stereo NavCam + LiDAR puck. |

```text
CON_EXC_01_Root                       (Origin 0, 0, 0 — ground plane center, +Z/-Z symmetrical!)
├── StructuralBattery_Chassis         (Flat 2.00x1.64x0.42 m slab @ y=0.36..0.78, Z-93 top plate, MLI belly, 4x corner HazCams, side 500V dock)
│   ├── WheelSteer_FL / FR / RL / RR  (4x independent steered bogie knuckles @ x=±1.06, z=±0.72)
│   │   └── SpringWheel_FL/FR/RL/RR   (OD 0.92 m x W 0.38 m non-pneumatic Ti mesh wheels, flush y=0.000)
│   ├── DrumArm_Front                 (Pivot: 0.00, 0.62, +0.86 — rotates X: -28° dig .. +65° high dump into hauler!)
│   │   └── BucketDrum_Front          (Pivot: 0.00, -0.18, +0.94 local — continuous 2.24 m overlapping-slot drum; rotates +X)
│   ├── DrumArm_Rear                  (Pivot: 0.00, 0.62, -0.86 — mirror of front arm; rotates X: +28° dig .. -65° high dump!)
│   │   └── BucketDrum_Rear           (Pivot: 0.00, -0.18, -0.94 local — counter-rotates -X against Front Drum!)
│   └── SensorStalk_Pivot             (Pivot: +0.58, 0.78, +0.25 — folds flat for transport)
│       ├── NavCam_Head_Yaw           (Compact white stereo camera bar @ y=1.74)
│       └── LiDAR_Puck                (Solid-state 360° optical ring @ y=1.84)
```

## 1.4 Hard-Sci-Fi Material & Weathering Spec
- **Structural Battery Slab Sides & Arm Cheeks:** Bead-blasted dark anodized aluminum-titanium (`#363B42`, `metallic = 0.62`, `roughness = 0.48`) with narrow muted Meridian safety-ochre trim bands (`#B87822`, `roughness = 0.54`) on the outer drum-arm edges & lifting eyes.
- **Top Thermal Radiator Plate:** Flat matte-white Z-93 thermal coating (`#DCDAD4`, `roughness = 0.78`) spanning the flat battery slab top with thin recessed seam grids.
- **Underbelly WEB & Arm Flex Boots:** Crinkled gold Kapton MLI (`#B88B36`, `metallic = 0.82`, `roughness = 0.36`) behind lightweight perforated skid-mesh + dark grey pleated PTFE joint dust boots.
- **Hollow Overlapping-Blade Drums & Spring Wheels:** Bare dark titanium-steel drum shells (`#4B4F56`, `metallic = 0.76`, `roughness = 0.44`) with bright wear-polished carbide scoop lips (`#959AA2`, `metallic = 0.90`, `roughness = 0.26`) and heavy reddish-brown Arcadia basalt dust (`#7D4B34`, `roughness = 0.94`) packed into scoop slots and spring-wheel treads.
- **Stencils:** Crisp dark-charcoal markings on arm flanks: **`MERIDIAN // CON-EXC-01`** · **`RASSOR-CLASS · 400V DC`**.

## 1.5 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA KSC Swamp Works RASSOR 2.0 / IPEx extraterrestrial aerospace engineering turnaround sheet of a symmetrical dual-end counter-rotating Martian regolith excavator ("CON-EXC-01"), four clean views neatly arranged on a flat neutral mid-grey studio background (#808080): exact orthographic Front view, exact orthographic Left Side profile view, exact orthographic Rear view, and a 3/4 hero perspective view. STRICTLY extraterrestrial robotic silhouette — NO Earth bulldozer cab, NO bulky engine box, NO human-sized hull, NO rear dump bin, NO chrome, NO glowing neon. Proportions: 4.50 m long, 2.52 m wide, chassis slab only 0.42 m thick (roof height 0.78 m, slim folding sensor stalk 1.85 m tall). Built around a razor-flat, low-slung, fore-and-aft symmetrical rigid structural battery-pack skateboard chassis in dark gunmetal titanium (#363B42) with a flat zenith matte-white Z-93 thermal radiator top deck, gold Kapton MLI belly wrap behind perforated skid guards, 4 tiny flush recessed corner ground-clearance cameras, and one slender collapsible carbon-fiber mast with a compact white stereo NavCam and small LiDAR puck. Rides on 4 large open-weave non-pneumatic titanium spring-mesh wheels (NASA Glenn spring-tire style, 0.92 m diameter) on independent steered hub motors. BOTH the front end AND the rear end feature symmetrical twin articulated aluminum box-truss arms (muted safety-ochre edge trim #B87822, dark pleated PTFE joint bellows) holding TWO full-width continuous 2.24 m hollow cylindrical counter-rotating RASSOR bucket drums (driven from the outer arm ends — ZERO center shaft gap). CRITICAL SCOOP DETAIL: both hollow drums feature wide, curved, staggered hooded intake scoop blades (340 mm wide blades arranged in staggered helical rows whose lateral cutting paths overlap by 60-150 mm across 100% of the drum width — ZERO narrow spikes and ZERO longitudinal gaps between blades!). Realistic fine reddish-brown Arcadia Martian dust caked in wheel meshes and inside drum scoop slots, subtle stenciling "MERIDIAN // CON-EXC-01", crisp aerospace technical illustration lighting, consistent exact proportions across all four views.`

---

# VEHICLE 2: `CON-HAUL-01` — Meridian Modular EV Skateboard Carrier (Astrolab FLEX / Chariot Class) w/ Quick-Lock Basalt Skip

## 2.1 Manifest, Mass Budget & Real Mars Engineering Rationale

- **Manifest SKU:** `CON-HAUL-01` (`docs/MANIFEST.csv` Row 72 — Ship 3, `2036-01-09` arrival)
- **Earth Launch Mass:** **`1,850.0 kg`** (`1,280 kg` Modular EV Skateboard Mobility Base + `570 kg` Quick-Lock `1.5 t` Basalt Dump Skip & ISO Twist-Lock Adapters) → Mars Empty Weight: **`6.88 kN` (`702 kgf`)** · Loaded w/ `1,500 kg` basalt: **`12.46 kN` (`1,270 kgf`)**.
- **Design Lineage:** **Tesla structural cell-to-pack EV skateboard** + **Astrolab FLEX / NASA JSC Chariot** flat modular lunar/Mars mobility carrier.
- **Why ZERO Nose Cab & Why Modular Skateboard Wins:**
  - Rev 1.0's white front "avionics box" wasted `30%` of the vehicle's deck length on empty air. Modern automotive/spaceflight power electronics + autonomy compute fit in a flat `45 mm`-thick coldplate card buried inside the battery pack itself!
  - By turning **100% of the chassis into a razor-thin (`0.26 m` thick) rigid structural Li-ion battery slab** on 4 independently steered titanium spring-mesh wheels, the **entire `3.20 × 1.96 m` upper deck becomes a flat universal payload bay** with 4 standard aerospace corner twist-locks:
    1. **Phase 1–2 Printing Configuration:** Carries a low-CG **quick-lock `1.5 t` (`1.15 m³`) tipping basalt hopper skip** (shuttling `~1,400 t` regolith from Borrow Pile to Gantry Silo via 100% bidirectional driving — zero tight U-turns!).
    2. **Multi-Role Outpost Utility Configuration:** In 60 seconds, twist-locks release the skip so the **exact same EV skateboard** carries Starship cargo pallets, `HAB-B2-AIRL` airlock crates, binder supersacks, OR **piggybacks folded `CON-ROOF-01`** between hab bays!

### Mass Breakdown (`1,850 kg` Total — Exact Match to `MANIFEST.csv`)
| Subsystem | Mass (kg) | Engineering Rationale |
|---|---:|---|
| **Rigid Structural Cell-to-Pack Battery Skateboard** (`3.40 × 1.98 × 0.26 m`, `55 kWh` heated 400 V DC pack, integrated top coldplate/Z-93 radiator perimeter, flush underside/side `500 V DC` dry-mate auto-dock charge contacts, buried avionics slice) | `740` | Structural battery *is* the chassis frame — ultra-low CG (`y = 0.49 m` unloaded), zero fake cab or engine compartment. |
| **4× Independently Steered Articulated Suspension Legs + Non-Pneumatic Titanium Spring-Mesh Wheels** (`OD = 0.84 m`, `W = 0.34 m`, sealed in-wheel hub motors, ±90° steering for crab & zero-turn) | `430` | Active ride-height leveling keeps the deck dead-flat when tipping into the Gantry Silo on sloped regolith; zero rubber-track drag or breakage. |
| **Minimal Distributed Sensor Suite** (`4×` flush corner ground-clearance HazCams + `2×` flush front/rear mm-wave radar plates + `1×` slender folding carbon-fiber LiDAR/NavCam mast + flush amber corner LED strips) | `65` | Virtually zero visual clutter; mm-wave radar punches right through dump dust plumes. |
| `4×` Aerospace ISO-style motorized deck twist-locks & tie-down rail channels | `45` | Enables 60-second swap between basalt skip, cargo pallets, and folded crane carrier mode. |
| **Quick-Lock `1.5 t` Basalt Dump Skip Module** (chamfered abrasion-lined Al/Ti hopper bed, `52°` twin electric ball-screw lift actuators in PTFE bellows, gravity-latch rear chute) | `570` | Full-length low-CG skip (`H_rim = 1.44 m` — easily loaded by `CON-EXC-01` overhead drums; steep `52°` dump defeats electrostatic dust sticking). |
| **Total (`CON-HAUL-01` Complete)** | **`1,850`** | Exact `1,850.0 kg` match to `docs/MANIFEST.csv` Row 72! |

## 2.2 Exact Bounding Box & Articulated GLB Rig (Synced to Codebase)

Synced directly to `wave2_construction_controller.gd` (L437–456, North Street haul corridor `z = 20.6..22.8 m`, clearing `SEV-1`, `MarsTrailheadSignpost`, and `CON-PRT-01` South rail):

| Dimension | Exact Target (m) | Notes |
|---|---:|---|
| **Overall Length (`Z`)** | **`3.40 m`** (`z ∈ [-1.70, +1.70]`) | 100% bidirectional symmetrical skateboard slab (`3.20 m` deck + `0.10 m` end bumpers w/ flush radar/HazCams). |
| **Overall Width (`X`)** | **`2.24 m`** (`x ∈ [-1.12, +1.12]`) | Battery slab `1.64 m` wide between wheels; 4× titanium spring wheels centered at `x = ±0.95 m` (`W = 0.34 m` → outer edge `±1.12 m`). |
| **Skateboard Deck Surface (`Y`)** | **`0.62 m`** (`slab y ∈ [0.36, 0.62 m]`) | Razor-thin **`0.26 m` thick** structural battery slab with **`0.36 m` clean boulder clearance** underneath! |
| **With Basalt Skip Mounted (`Y`)** | **`1.44 m`** rim (`1.78 m` folding mast tip) | Low-CG silhouette (`2.68 m` peak height when skip tips to `52°` at the Gantry Silo). |

```text
CON_HAUL_01_Root                      (Origin 0, 0, 0 — ground plane center, +Z/-Z bidirectional)
├── EV_Skateboard_Slab                (Razor-flat 3.20x1.64x0.26 m structural battery pack @ y=0.36..0.62, 4x corner HazCams, flush charge dock, 4x twist-locks)
│   ├── WheelSteer_FL / FR / RL / RR  (4x independent steered strut knuckles @ x=±0.95, z=±1.22)
│   │   └── SpringWheel_FL/FR/RL/RR   (OD 0.84 m x W 0.34 m non-pneumatic Ti spring-mesh wheels, flush y=0.000)
│   ├── SensorMast_Folding            (Pivot: +0.72, 0.62, +1.48 — slim CFRP stalk w/ compact LiDAR + NavCam, folds flat for oversized cargo!)
│   └── BasaltSkip_Module             (Swappable payload anchored to 4x deck twist-locks!)
│       ├── SkipFrame_Base            (Low subframe latching onto EV_Skateboard_Slab @ y=0.62)
│       ├── DumpBed_Pivot             (Pivot: 0.00, 0.72, -1.46 — rotates X: 0° travel -> -52° steep dump!)
│       │   ├── Tailgate_Pivot        (Pivot: 0.00, 0.66, -0.04 local — swings open on tip)
│       │   └── BasaltLoad_Mesh       (Heaped regolith load inside skip)
│       └── LiftActuator_Port / Stbd  (Twin electric ball-screws w/ grey PTFE bellows)
```

## 2.3 Hard-Sci-Fi Material & Weathering Spec
- **Structural Battery Skateboard Slab:** Matte dark anodized gunmetal aluminum-titanium (`#30343A`, `metallic = 0.64`, `roughness = 0.46`) with brushed bare aluminum chamfered corner crash rails (`#9EA4AC`), recessed black mm-wave radar flush panels, copper/silver flush side dry-mate charging pads, and thin white Z-93 thermal edge strips.
- **Quick-Lock Basalt Skip:** Clean industrial folded sheet-aluminum/steel faceted hopper in muted weathered Meridian safety-ochre (`#BD7D26`, `metallic = 0.14`, `roughness = 0.54`) with bare scratched upper lip, matte dark dusty interior (`#523A2E`, `roughness = 0.88`), and exposed titanium corner twist-lock castings so its **modularity** reads at a glance!
- **Titanium Spring-Mesh Wheels:** Brushed dark titanium wire mesh (`#52565E`, `metallic = 0.78`, `roughness = 0.44`) heavily dusted in Arcadia red-ochre regolith around outer grouser chevrons.
- **Stencils:** **`MERIDIAN // HAUL-01`** · **`MODULAR EV DECK · 1500 KG CAP`** on skip flank; **`400V STRUCTURAL PACK — NO STEP`** on skateboard side rail.

## 2.4 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA JSC Chariot / Astrolab FLEX / Tesla structural EV skateboard aerospace engineering turnaround sheet of an autonomous Martian modular regolith hauler ("CON-HAUL-01"), four clean views neatly arranged on a flat neutral mid-grey studio background (#808080): exact orthographic Front view, exact orthographic Left Side profile view, exact orthographic Rear view, and a 3/4 front-left hero perspective view. STRICTLY extraterrestrial EV skateboard silhouette — ZERO truck cab, ZERO front white avionics nose box, ZERO engine hood, ZERO tank tracks, ZERO chrome, ZERO glowing neon. Proportions: 3.40 m long, 2.24 m wide, 1.44 m tall at hopper rim (1.78 m at thin mast tip). The lower vehicle is an ultra-thin, razor-flat, fore-and-aft symmetrical 0.26 m-thick rigid structural lithium-ion battery skateboard slab in dark gunmetal anodized titanium (#30343A) with high 0.36 m ground clearance, riding on 4 wide independently-steered open-weave non-pneumatic titanium spring-mesh wheels (0.84 m diameter) with sealed in-wheel hub motors. Electronics are completely buried inside the flat slab: only 4 tiny flush recessed corner ground-clearance cameras, flush dark radar bumper inserts, flush side copper-steel auto-charging dock contacts, and one thin folding carbon-fiber mast on a front corner holding a tiny LiDAR puck and amber beacon. Resting cleanly across 100% of the flat top deck on 4 visible aerospace corner twist-locks is a modular low-profile faceted basalt dump hopper skip painted in weathered muted safety-ochre (#BD7D26), hinged at the rear with twin compact electric ball-screw lift cylinders (grey dust bellows, no wet hydraulic hoses) and partially filled with dusty dark Martian basalt gravel. Clean dark stenciling reads "MERIDIAN // HAUL-01" and "MODULAR EV DECK · 1500 KG". Fine reddish-brown Mars dust weathering across lower spring wheels and skip edges, crisp technical illustration lighting, consistent accurate proportions across all four views.`

---

# VEHICLE 3: `CON-ROOF-01` — NASA LaRC LSMS Folding Articulated Truss Crane

## 3.1 Manifest, Mass Budget & Real Mars Engineering Rationale

- **Manifest SKU:** `CON-ROOF-01` (`docs/MANIFEST.csv` Row 73: `920.0 kg` kit = `270 kg` West Casting Jig + **`650.0 kg` Folding Articulated Truss Crane Unit**)
- **Design Lineage:** Direct adaptation of **NASA Langley Research Center's LSMS** *(Lightweight Surface Manipulation System — L35/L100 flight-validated cable-stayed folding lunar/Mars gantry-crane manipulator)* mounted on a **wide, flat folding-outrigger transit sled**.
- **How Rev 2.0 Completely Solves Director Samuel's Tip-Over Critique:**
  1. **NO fixed upright `9 m` tower on wheels!** Instead of driving around like an inverted pendulum, `CON-ROOF-01` is an **articulated folding cable-stayed space-truss manipulator** (waist slewing pedestal + folding kingpost + hinged shoulder main truss boom + hinged elbow forearm jib).
  2. **STOWED TRANSIT MODE (`H = 1.44 m` flat!) — Physically Impossible to Tip Under Acceleration or Braking:**
     - During relocation between hab bays (`H4 → H5 → H6`), the kingpost, main truss boom, and forearm jib **fold completely flat horizontally** into a compact `4.60 × 2.70 × 1.44 m` low-CG package (`CG height = 0.56 m` above ground!).
     - Even better, its central base frame shares **Meridian's standard ISO corner twist-lock spacing**, so it can EITHER roll slowly on its own **wide `2.70 m`-stance towable 4-wheel outrigger sled** (pulled behind `SEV-1` or `CON-EXC-01`) **OR latch piggyback straight onto `CON-HAUL-01`'s modular EV skateboard**!
  3. **DEPLOYED HOIST MODE — Ground-Level ISRU Basalt Ballast Tray (`y = 0.65 m`, NOT 8 m in the air!):**
     - Upon arrival at `active_xz + (0, -9.0)` (`z = +21.0 m` on North Street), four telescoping X-pattern aluminum outriggers deploy to a rock-solid **`4.20 m × 4.20 m` stance** with wide sand-pads and screw-in helical regolith ground anchors.
     - A **collapsible steel-mesh ISRU Counterweight Tray built LOW onto the rear outrigger deck (`y = 0.65 m`, `z = -2.60 m`)** is filled directly by `CON-EXC-01` / `CON-HAUL-01` with **`1,600 kg` of local Arcadia basalt regolith** (`0 kg` Earth launch mass!). Keeping the `1.6 t` ballast at ground level keeps the deployed CG ultra-low and eliminates any top-heavy counterweight oscillation!
     - Once ballasted and anchored, the LSMS truss boom unfolds upward (`7.6 m` hook clearance, `9.0 m` reach) to lift `800 kg` (`2,976 N` / `303 kgf` on Mars!) cured vaulted roof panels cleanly onto Block 2 walls!
     - Before moving to the next hab, a bottom trap-door on the ballast tray dumps the local basalt back onto the ground, outriggers retract, and the LSMS truss folds flat to `1.44 m`!

### Exact Quantitative Stability Proofs (Both Modes!)

#### A. Stowed Transit Mode — Dynamic Tipping Proof (`H_max = 1.44 m`, `h_CG = 0.56 m`)
| Stability Check | Geometry (`W = 2.70 m`, `L_wb = 3.40 m`, `h_CG = 0.56 m`) | Mars Result | vs. Max Wheel Traction ($\mu_{\max} = 0.65 \Rightarrow 2.42\text{ m/s}^2$) |
|---|---|---|---|
| **Static Roll Tip Angle** | $\arctan(1.35 / 0.56)$ | **`67.5°`** | Cannot roll even on `30°` crater slopes (`>2.2×` margin) |
| **Longitudinal Brake/Accel Tip Limit** | $a_{\text{tip,long}} = 3.72 \times (1.70 / 0.56)$ | **`11.29 m/s²`** (`3.04 g_Mars`) | **`4.67×` higher than max tire grip** — tires always slide long before tipping! |
| **Lateral Cornering Tip Limit** | $a_{\text{tip,lat}} = 3.72 \times (1.35 / 0.56)$ | **`8.97 m/s²`** (`2.41 g_Mars`) | **`3.71×` higher than max tire grip** — physically impossible to tip during transit! |

#### B. Deployed Hoist Mode — Overturning Moment Proof (`800 kg` Roof Panel @ `9.0 m` Reach)
| Moment Term (about front outrigger pivot at `z = +2.10 m`) | Mass (kg) | Mars Force (N) | Lever Arm (m) | Moment (`kN·m`) |
|---|---:|---:|---:|---:|
| **Payload:** Vaulted lavacrete roof panel at hab centerline (`z = +9.0 m`) | `800` | `2,976` | `+6.90` (tip) | **`-20.53`** |
| **Unfolded LSMS CFRP/Al Truss Boom & Spreader** (CG `z = +4.2 m`) | `140` | `521` | `+2.10` (tip) | **`-1.09`** |
| **Total Overturning Moment** | — | — | — | **`-21.62 kN·m`** |
| **Ground-Level Rear ISRU Basalt Ballast Tray (`z = -2.60 m`, `y = 0.65 m`)** | `1,600` *(ISRU)* | `5,952` | `-4.70` (restore) | **`+27.97`** |
| **Crane Sled Base, Waist Slewing Ring & Outriggers (`z = 0.0 m`)** | `510` | `1,897` | `-2.10` (restore) | **`+3.98`** |
| **Total Passive Restoring Moment** | — | — | — | **`+31.95 kN·m`** |
| **Passive Unanchored Safety Factor** | — | — | `31.95 / 21.62` | **`1.48×` PASS** *(**`> 2.4×`** with 4× helical ground stakes!)* |

### Mass Breakdown (`650 kg` Earth-Launched Crane Unit — Exact Match to `MANIFEST.csv`)
| Subsystem | Mass (kg) | Engineering Rationale |
|---|---:|---|
| Wide low-slung towable folding-outrigger sled (`W = 2.70 m` stowed → `4.20 × 4.20 m` deployed X-outriggers, `4×` titanium spring-mesh tow wheels, `4×` articulated sand-pads + helical ground augers, ISO skateboard twist-lock base points) | `245` | Ultra-wide, ultra-low CG stance guarantees `67.5°` roll stability in transit and zero ground sink during hoisting. |
| Sealed harmonic waist slewing pedestal (`y = 0.72 m`) + collapsible **rear ground-level ISRU basalt ballast crib** (`55 kg` empty steel/Kevlar mesh hopper w/ bottom dump trapdoor) | `120` | Lowers the `1,600 kg` local rock ballast right onto the rear outrigger deck (`y = 0.65 m`) so `CON-HAUL-01` / `CON-EXC-01` loads it effortlessly! |
| **NASA LaRC LSMS Folding Articulated CFRP/7075-Al Space-Truss Boom** (`4.8 m` main shoulder truss + `5.2 m` articulated elbow forearm truss + folding kingpost spreader + Dyneema/stainless tension tendons) | `165` | Folds accordion-flat to `H = 1.44 m` for transit; unfolds to `9.0 m` reach × `7.6 m` hook height with aerospace open-lattice efficiency! |
| Base-mounted geared brushless electric winches (`400 V DC` umbilical from H1/hab bus + **EVA manual hand-crank backup**), `4.40 m` twin-lug aluminum roof-panel spreader bar, load-cell display & slim amber apex strobe | `120` | Keeping winches down on the waist pedestal (NOT out on the boom!) drops CG even lower and lets Nadya reach the manual hand-crank standing on the ground! |
| **Total Earth-Launched Crane Unit** | **`650`** | `+ 270 kg` West Casting Jig = **`920.0 kg`** exact `CON-ROOF-01` manifest line! |

## 3.2 Exact Bounding Box & Articulated GLB Rig (Synced to Codebase)

Synced directly to `wave2_construction_controller.gd` (L457–470, parked at `active_xz + (0, -9.0)` = `z = +21.0 m`, clearing Block 2 South wall `+24.60 m` by `1.50 m` even with `4.20 m` outriggers deployed, and reaching past the `z = +30.0 m` hab roof centerline!):

| Configuration | Exact Envelope (`L × W × H`) | Notes |
|---|---|---|
| **Mode A — Stowed Transit** | **`4.60 m L × 2.70 m W × 1.44 m H`** | Kingpost & truss boom folded completely flat horizontally; `h_CG = 0.56 m`, `67.5°` static roll angle! |
| **Mode B — Deployed Hoist** | **`4.20 × 4.20 m` outrigger stance · `9.0 m` reach · `8.4 m` elbow apex (`7.6 m` hook)** | Spreader bar `4.40 m` twin-lug span (`±2.20 m`) matches `Wave2ConstructionController` vaulted roof panels identically! |

```text
CON_ROOF_01_Root                      (Origin 0, 0, 0 — ground plane center, +Z toward Hab)
├── Sled_Base_Chassis                 (Low 2.70 m wide sled w/ 4x stowed/towable Ti mesh wheels, ISO twist-lock mounts, winch power box)
│   ├── Outrigger_FL / FR / RL / RR   (4x telescoping X-outriggers folding from 2.70 m -> 4.20 m stance + sand-pads + helical augers)
│   └── LSMS_Waist_Yaw                (Pivot: 0.00, 0.72, 0.00 — rotates Y ±180°; carries ground-level winches & rear ballast tray!)
│       ├── ISRU_BallastTray_Low      (Pivot: 0.00, -0.07, -2.60 local -> y=0.65 m! Collapsible mesh crib packed w/ 1,600 kg Mars basalt)
│       ├── Kingpost_Strut_Pitch      (Pivot: 0.00, 0.20, -0.40 local — folds flat for transit / stands erect for tension cables)
│       └── LSMS_Shoulder_Pitch       (Pivot: 0.00, 0.25, +0.30 local — 4.8 m open CFRP/Al truss main arm; folds horizontal!)
│           └── LSMS_Elbow_Pitch      (Pivot: 0.00, 0.00, +4.80 local — 5.2 m open CFRP/Al truss forearm jib; folds back over main arm!)
│               └── HoistSheave_Tip   (Pivot: 0.00, 0.00, +5.20 local)
│                   ├── HoistCable_Mesh        (Scalable twin stainless wire ropes)
│                   └── HookSpreader           (Translates Y for hoist drop; 4.40 m twin-lug aluminum spreader bar)
│                       └── PayloadAttach_Socket (Empty socket for active RoofPanel mesh!)
```

## 3.3 Hard-Sci-Fi Material & Weathering Spec
- **Articulated Space-Truss Arms (Main Boom, Forearm & Kingpost):** Bare bead-blasted 7075-T6 aluminum end fittings & clevis joints (`#A3A8AE`, `metallic = 0.78`, `roughness = 0.36`) joined by slender matte dark-charcoal carbon-fiber (CFRP) lattice tubes (`#24272B`, `metallic = 0.12`, `roughness = 0.45`) and thin braided stainless steel tension cables — unmistakable **NASA Langley LSMS aerospace spacecraft-manipulator aesthetic**!
- **Wide Sled Frame, Outriggers & Waist Pedestal:** Dark gunmetal structural aluminum (`#34383F`, `metallic = 0.62`, `roughness = 0.48`) with muted Meridian safety-ochre accents (`#BD7D26`, `roughness = 0.52`) ONLY on outrigger beams, waist turret collar, and spreader bar ends.
- **Ground-Level ISRU Basalt Ballast Crib:** Welded galvanized dark-steel mesh hopper (`y = 0.65 m`, sitting low behind the waist pedestal!) visibly loaded with dark dusty reddish-grey Arcadia basalt cobbles & woven ballast bags (`MERIDIAN // CON-ROOF-01` · `LOAD 1600 KG ISRU BALLAST LOW TRAY BEFORE UNFOLD`).
- **Base Winch & Controls:** White Z-93 thermal cover over dual brushless hoist winches down at waist level + exposed anodized manual EVA crank handle + subtle amber warning LED on elbow apex.

## 3.4 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA Langley LSMS (Lightweight Surface Manipulation System) aerospace engineering turnaround sheet of a compact folding articulated Martian truss crane ("CON-ROOF-01"), four clean views neatly arranged on a flat neutral mid-grey studio background (#808080): (1) Top-Left: STOWED TRANSIT MODE Left Side orthographic profile showing the entire crane folded completely flat horizontally (only 1.44 m tall, 4.60 m long, ultra-low center of gravity) resting on a wide 2.70 m low-slung sled with 4 non-pneumatic titanium spring-mesh wheels; (2) Top-Right: DEPLOYED HOIST MODE Left Side orthographic profile showing 4 wide X-pattern telescoping outriggers extended to 4.20 m with wide sand-pads and ground anchor stakes, a LOW ground-level rear steel-mesh counterweight tray (at 0.65 m height, NOT high in the air!) filled with dusty reddish-grey Martian basalt rocks and ballast bags, and the slender open carbon-fiber and anodized aluminum triangular space-truss articulated boom (folding kingpost, hinged shoulder arm, hinged elbow forearm, thin stainless tension cables) unfolded upward to 8.4 m height and 9.0 m reach suspending a 4.4 m horizontal aluminum spreader bar; (3) Bottom-Left: DEPLOYED Front orthographic view showing the wide 4.20 m outrigger stance and centered articulated truss; (4) Bottom-Right: DEPLOYED 3/4 hero perspective view. STRICTLY aerospace spacecraft truss manipulator aesthetic (NASA LaRC LSMS) — NO Earth tower crane, NO upright wheeled tipping tower, NO elevated aerial counterweight, NO cab, NO chrome, NO glowing neon. Materials: matte dark carbon-fiber truss tubes, bead-blasted anodized aluminum clevises, gunmetal sled base, muted safety-ochre (#BD7D26) outrigger legs and spreader ends, white Z-93 winch covers down at waist height with an EVA hand-crank, clean dark stenciling "MERIDIAN // CON-ROOF-01". Light reddish Martian dust on outrigger pads and wheels, crisp technical illustration lighting, consistent accurate proportions across all four views.`

---

## 4. Rev 2.0 Stage 1 → Stage 2 Readiness Matrix

| Asset SKU | Flight Heritage | Earth Mass | Envelope (`L × W × H`) | Key Engineering Upgrades Over Rev 1.0 | Stage 2 Prompt |
|---|---|---|---|---|---|
| **`CON-EXC-01`** | **NASA KSC RASSOR 2.0 / IPEx** | `2,850 kg` *(lean Rev 2.0; `8,400 kg` Ship 1 budget line)* | `4.50 × 2.52 × 0.78 m` slab (`1.85 m` stalk) | Killed fake Caterpillar body & rear bin; **true symmetrical front+rear counter-rotating hollow drums**; **`126%` laterally overlapping `340 mm` curved scoop blades (ZERO gaps!)**; outboard drives (ZERO center gap); flat structural battery slab + 4 Ti spring wheels! | Ready (§1.5) |
| **`CON-HAUL-01`** | **Tesla Structural Pack + Astrolab FLEX / Chariot** | `1,850 kg` *(exact Ship 3 match)* | `3.40 × 2.24 × 0.62 m` deck (`1.44 m` skip rim) | Killed fake white truck nose cab completely; **`0.26 m`-thick structural EV battery skateboard** on 4 steered Ti spring wheels; ~0-volume buried avionics + 4 flush corner HazCams; **100% deck = ISO twist-lock modular bay** carrying quick-lock `1.5 t` basalt skip (swaps to pallets/crane carrier in 60 s)! | Ready (§2.4) |
| **`CON-ROOF-01`** | **NASA Langley LSMS Folding Truss Crane** | `650 kg` *(+ `1,600 kg` low ground-level ISRU ballast)* | **Stowed:** `4.60 × 2.70 × 1.44 m`<br>**Deployed:** `4.20 × 4.20 m` stance · `9.0 m` reach | Killed tip-prone upright wheeled tower crane; **folds completely flat at `1.44 m`** (`67.5°` roll angle, `3.04 g_Mars` longitudinal tip limit — physically impossible to tip accelerating/braking!); **ISRU basalt ballast lowered to `y = 0.65 m` ground deck** (`1.48×` passive / `>2.4×` staked stability)! | Ready (§3.4) |

*Ready for immediate Director Samuel review & Stage 2 Orthographic Turnaround Sheet generation!*
