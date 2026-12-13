# Watney Protocol — Mixamo Animation Shopping List & Download Guide

> **Drop-In Folder:** `C:\Users\Samuel\Documents\Mars\Blender Toys\`  
> **Pipeline Auto-Scanner:** `tools/blender/build_harlan_stage3.py` (automatically scans `Blender Toys\` recursively for `.fbx` clips, skips `X Bot.fbx`, and retargets onto our 53-bone `rig.game_engine` skeleton).  
> **License:** Adobe Mixamo animations are royalty-free for commercial games (no attribution required).

---

## 1. Global Settings (Same for EVERY Download)

### Does "Body Type" / Preview Character Matter When Exporting `Without Skin`?
**Yes — slightly, so keep it uniform!** Even when you export `Without Skin`, Mixamo bakes the preview character's shoulder width, hip height, and arm-clearance offsets into the `.fbx` animation curves.
- **Rule:** Keep Mixamo's active character set to **`X Bot`** (which you already have in `Blender Toys\X Bot.fbx`) for **every single clip** below — male AND female crew alike. Our Blender 5.3.1 retargeter removes static rest-pose offsets and maps cleanly onto both male and female MPFB2 proportions when every source clip shares the exact same `X Bot` baseline.

### Download Dialog Settings (Every Clip)
| Setting | Exact Value | Why |
|---|---|---|
| **Format** | `FBX Binary (.fbx)` | Fastest, cleanest Blender 5.3.1 import |
| **Skin** | `Without Skin` | Tiny files (~200 KB–1 MB), zero duplicate meshes |
| **Frames per Second** | `30` | Clean resampling into our 50 fps NLA bake |
| **Keyframe Reduction** | `none` | Preserves subtle breathing, finger/wrist nuance, and foot contact |

### Which Mixamo Preview Sliders Actually Matter?
| Slider / Toggle | Rule |
|---|---|
| **`In Place` checkbox** | **CRITICAL — MUST CHECK** on **all walking / locomotion clips** so Godot's `CharacterBody3D` drives navigation cleanly without double-translating the mesh. Leave unchecked on stationary/sit/stand/sleep clips. |
| **`Overdrive`** | Controls clip speed (`50` = normal). Only change where listed below (e.g., `~38` on `Walking` gives Harlan's unhurried professor amble). |
| **`Character Arm-Space`** | Controls how far arms clear the torso (`50` = default). Keep `50` on `X Bot` unless specified (`55–60` on heavy-torso or relaxed-arm clips prevents hand/hip clipping). |
| **`Trim`** | Leave default `[0, 100]` unless specifically noted below. |
| **`Mirror`** | Leave **unchecked** unless specifically noted. |
| **Other sliders (`Breathing`, `Stance`, `Energy`, etc.)** | Only appear on a few clips — leave at **default (`50`)** unless explicitly listed in the tables below. |

---

## 2. Batch 1 — Dr. Harlan Reeves (Immediate Priority · 4 Clips)

Save these 4 files into **`C:\Users\Samuel\Documents\Mars\Blender Toys\01_harlan\`** using these **exact filenames** (`01_harlan\` guarantees Harlan's current auto-scanner picks them up first automatically, even after Batch 2 is added!).

| # | Save Filename (`01_harlan\...`) | Mixamo Search Term | Exact Clip Name to Pick | `In Place` | Per-Clip Slider Tweaks | Notes |
|---|---|---|---|---|---|---|
| **1** | `harlan_idle_breathing.fbx` | `Breathing Idle` | **Breathing Idle** *(relaxed standing idle, gentle chest rise)* | N/A | **Defaults** (`Overdrive 50`, `Arm-Space 55`, `Trim 0–100`) | Subtle chest breathing & weight micro-shift; our script layers his left-hand coffee mug hold cleanly on top. |
| **2** | `harlan_talk_explain.fbx` | `Talking` | **Talking** *(pick the calm, warm standing variant — NOT shouting/arguing!)* | N/A | **Defaults** (`Overdrive 45`, `Arm-Space 55`, `Trim 0–100`) | Slight `Overdrive 45` makes his professorial teaching gesture calm & unhurried. |
| **3** | `harlan_nod_approve.fbx` | `Head Nod Yes` | **Head Nod Yes** *(or `Weight Shift` / `Acknowledging` if cleaner)* | N/A | `Overdrive 45`, `Arm-Space 50`, `Trim 0–100` | Clean approving double-nod when player finishes a station. |
| **4** | `harlan_walk_amble.fbx` | `Walking` | **Walking** *(standard relaxed male casual walk — NOT strut, swagger, or injured)* | **CHECKED (`ON`)** | **`Overdrive 38`**, `Arm-Space 55`, `Trim 0–100` | Slowing `Overdrive` to **`38`** turns the standard walk into a natural, unhurried West Texas professor amble (~`0.95–1.0 m/s`). |

---

## 3. Batch 2 — Mars Crew Core Library (Next Up: Tessa & 12-Crew Hab Routines · 12 Clips)

Save these into **`C:\Users\Samuel\Documents\Mars\Blender Toys\02_crew\`** using these **exact filenames**. These 12 clips cover 90%+ of our 12-person Mars crew daily routines (sleeping/waking, morning hygiene, hab corridors, hydroponic lab benches, mess hall, and crew conversations).

| # | Save Filename (`02_crew\...`) | Mixamo Search Term | Exact Clip Name to Pick | `In Place` | Per-Clip Slider Tweaks | Crew Routine Use |
|---|---|---|---|---|---|---|
| **1** | `crew_walk_normal.fbx` | `Walking` | **Walking** *(brisk, neutral everyday walk)* | **CHECKED (`ON`)** | `Overdrive 50`, `Arm-Space 52`, `Trim 0–100` | Standard corridor & lab locomotion (`~1.25 m/s`) |
| **2** | `crew_walk_groggy.fbx` | `Tired Walk` *(or `Sad Walk`)* | **Sad Walk** *(or **Old Man Walk** / subtle sluggish walk — NOT zombie!)* | **CHECKED (`ON`)** | `Overdrive 42`, `Arm-Space 50`, `Trim 0–100` | Morning wake-up shuffle from bunk to shower (`walk_groggy`, `~0.68 m/s`) |
| **3** | `crew_idle_casual.fbx` | `Standing Idle` *(or `Neutral Idle`)* | **Neutral Idle** *(or **Weight Shift**)* | N/A | **Defaults** (`Arm-Space 52`) | Waiting at doors, listening to player, standing in hab |
| **4** | `crew_talk_casual.fbx` | `Talking` | **Talking** *(conversational two-hand or relaxed variant)* | N/A | **Defaults** (`Overdrive 48`, `Arm-Space 55`) | Crew-to-crew & player dialogue in mess/lab |
| **5** | `crew_wave_greeting.fbx` | `Waving` | **Waving** *(friendly casual single-hand wave — NOT frantic)* | N/A | `Overdrive 48`, `Arm-Space 52`, `Trim 0–100` | Greeting player in corridors / airlock |
| **6** | `crew_work_standing_bench.fbx` | `Button Pushing` *(or `Typing` / `Working`)* | **Button Pushing** *(or **Inspecting** / **Using Control Panel**)* | N/A | `Overdrive 45`, `Arm-Space 52`, `Trim 0–100` | Hydroponics NFT/DWC bench checks, autoclave, wall consoles |
| **7** | `crew_work_seated_typing.fbx` | `Typing` | **Typing** *(seated keyboard/console work)* | N/A | **Defaults** (`Overdrive 50`, `Arm-Space 52`) | Seated lab terminals, mission logs, comms desk |
| **8** | `crew_sit_idle.fbx` | `Sitting Idle` | **Sitting Idle** *(relaxed seated posture)* | N/A | **Defaults** (`Arm-Space 52`) | Mess hall dining, crew briefings, bunk edge |
| **9** | `crew_stand_to_sit.fbx` | `Stand To Sit` | **Stand To Sit** | N/A | **Defaults** (`Overdrive 50`, `Trim 0–100`) | Smooth transition into mess/lab chairs |
| **10** | `crew_sit_to_stand.fbx` | `Sit To Stand` | **Sit To Stand** | N/A | **Defaults** (`Overdrive 50`, `Trim 0–100`) | Smooth stand-up from chairs & bunk wake transition |
| **11** | `crew_reach_door_valve.fbx` | `Opening A Filing Cabinet` *(or `Press Button`)* | **Press Button** *(or **Reaching Out** — quick single-hand forward reach)* | N/A | `Overdrive 50`, `Arm-Space 50`, `Trim 0–100` | Sliding hab doors (`door_open`/`door_close`), shower valves, switches |
| **12** | `crew_sleep_lying.fbx` | `Sleeping Idle` *(or `Laying Sleeping`)* | **Laying Sleeping** *(calm breathing supine/side sleep loop)* | N/A | **Defaults** (`Overdrive 40`, `Trim 0–100`) | Crew bunks overnight (`sleep` routine state) |

---

## 4. Folder Layout Check (When Done)
```text
C:\Users\Samuel\Documents\Mars\Blender Toys\
├── X Bot.fbx                         (keep as reference — auto-skipped by pipeline)
├── 01_harlan\
│   ├── harlan_idle_breathing.fbx
│   ├── harlan_talk_explain.fbx
│   ├── harlan_nod_approve.fbx
│   └── harlan_walk_amble.fbx
└── 02_crew\
    ├── crew_walk_normal.fbx
    ├── crew_walk_groggy.fbx
    ├── crew_idle_casual.fbx
    ├── crew_talk_casual.fbx
    ├── crew_wave_greeting.fbx
    ├── crew_work_standing_bench.fbx
    ├── crew_work_seated_typing.fbx
    ├── crew_sit_idle.fbx
    ├── crew_stand_to_sit.fbx
    ├── crew_sit_to_stand.fbx
    ├── crew_reach_door_valve.fbx
    └── crew_sleep_lying.fbx
```

Once **Batch 1 (`01_harlan\`)** is dropped in, simply tell the team — our next Blender 5.3.1 run of `build_human_blender.py -- --preset harlan_reeves` will automatically detect and retarget all 4 Harlan clips with zero manual wiring!
