# Watney Protocol — Webcam Mocap Recording Shot List & Drop-In Guide

> **Master Webcam Drop Folder:** `C:\Users\Samuel\Documents\Mars\Blender Toys\mocap_raw\`  
> **Pipeline Converter:** `py -3 tools/mocap/video_to_anim.py --video "<path>" --name <clip_name> --fps 30 [--loop]`  
> **Shared Library Target:** `game/assets/npc/animations/crew_shared_anims.glb` (automatically inherited by Dr. Harlan Reeves and ALL 12 Mars crew members on our 53-bone `rig.game_engine` skeleton!)  
> **Unskinned Review Gate:** `powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target skeleton-review`

---

## 1. Master Folder Tree (Already Created on Your Drive!)

Drop your raw **720p / 30 fps Logitech webcam** recordings (`.mp4`, `.mkv`, or `.webm`) into these exact folders using the exact filenames below:

```text
C:\Users\Samuel\Documents\Mars\Blender Toys\
├── 01_harlan\                         ← DONE (5 Mixamo clips already baked & live!)
├── 02_crew\                           ← Mixamo core locomotion (1/12 downloaded so far)
└── mocap_raw\                         ← DROP YOUR WEBCAM RECORDINGS HERE
    ├── 01_locomotion_core\            ← Stairs & carrying (Mixamo handles flat walks better!)
    ├── 02_hab1_daily_routines\        ← Priority 1: Live Hab 1 Advance Crew daily life
    ├── 03_hab1_workstations_gym\      ← Priority 2: NOC HOTAS, Fab Shop, Utilities, Medbay, Gym
    └── 04_hab2_hab3_labs_social\      ← Priority 3: Hydro/Bio Labs, EVA suit checks, Doors
```

### Already On Disk (Zero Duplicate Effort — Do NOT Re-Record!)
| Existing Clip | File Already in `Blender Toys\` | Status |
|---|---|---|
| `idle_standing` | `01_harlan\harlan_idle_breathing.fbx` (11.67 s) | Live in `crew_shared_anims.glb` |
| `explain_gesture` | `01_harlan\harlan_talk_explain.fbx` (3.80 s) | Live in `crew_shared_anims.glb` |
| `nod_approve` | `01_harlan\harlan_nod_approve.fbx` (2.90 s) | Live in `crew_shared_anims.glb` |
| `walk` *(Harlan amble)* | `01_harlan\harlan_walk_amble.fbx` (1.80 s) | Live in `crew_shared_anims.glb` |
| `walk_start` *(Harlan)* | `01_harlan\harlan_walk_amble_start.fbx` (4.53 s) | Live in `crew_shared_anims.glb` |
| `crew_walk_normal_start` | `02_crew\crew_walk_normal_start.fbx` (3.17 s) | Live in `crew_shared_anims.glb` |

### Mixamo vs. Webcam Rule of Thumb (Save Yourself Effort!)
- **Grab from Mixamo (`02_crew\`, see `MIXAMO_ANIMATION_REQUESTS.md`):** Smooth cyclic flat-floor locomotion (`crew_walk_normal.fbx`, `crew_walk_groggy.fbx`, `crew_stand_to_sit.fbx`, `crew_sit_to_stand.fbx`, `crew_sleep_lying.fbx`). Mixamo optical mocap nails steady-cadence footfalls without needing a 6-meter runway in front of your webcam!
- **Film on your 720p Logitech Webcam (`mocap_raw\`):** Expressive Mars-specific workstation, tool, card-game, HOTAS teleops, gym, galley, and lab acting that **does not exist on Mixamo** — these are fast, fun, seated or in-place 6–12 second takes!

---

## 2. Quick 5-Rule Webcam Setup Cheat Sheet

1. **Camera Distance & Height:** Place webcam **`~2.5–3.0 m`** away at chest/navel height (`~1.1 m` off the floor), landscape `1280×720 @ 30 fps` (`.mp4`, `.mkv`, or `.webm`).
2. **Full Head-to-Toe Framing:** Keep your head, hands (even when raised!), AND feet visible inside the frame with ~15 cm margin. For seated/chair takes, angle the chair **30–45° three-quarter** to the camera so arm depth reads clearly!
3. **Clean Background & Contrast:** Plain/uncluttered background, even front lighting (no bright window directly behind you), and wear fitted contrast clothing (avoid baggy black-on-black so elbow/wrist angles pop on the contact sheet!).
4. **1-Second Bookends:** Start AND end every take with **~1 second of calm neutral standing (or neutral seated) pose** so `video_to_anim.py` trims clean loop seams & one-shot entry/exit!
5. **Clip Length Discipline:** Keep loops **`6–10 s`** (perform 2–3 natural cycles so we pick the cleanest loop!) and one-shots **`4–7 s`**.

---

## 3. Prioritized Recording Shot Lists

### Priority 1 — Hab 1 Daily Life & Recreation Routines (`hab1_crew_routines.gd` — LIVE RIGHT NOW!)
*Used immediately by **Nadya Koroleva, Cal MacLeod, Mateo Delgado, and Dr. Samira Al-Mansoor** in Hab 1 (`H1-BERTH`, `HYG W/E`, `Galley`, `Lounge/TV`, `Cards`, and the 56.2° Ship's Stair).*

| Exact Filename | Drop Folder (`mocap_raw\...`) | Mode | Target Dur | Props / Setup | Routine / NPCs Using It |
|---|---|---|---:|---|---|
| `idle_standing_relaxed.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | None (standing, relaxed weight shift, slight breath) | Shared non-Harlan crew neutral standing idle |
| `sleep_lie_down.mp4` | `02_hab1_daily_routines\` | One-shot | `5–6 s` | Bench/bed/couch edge (sit → swing legs up → lie back) | Berth bedtime transition (`berth_*`) *(or use Mixamo)* |
| `sleep_loop.mp4` | `02_hab1_daily_routines\` | Loop | `6–8 s` | Lying on back/side, calm slow breathing | Overnight bunk sleep (`berth_*`) *(Mixamo `Laying Sleeping` also great!)* |
| `hygiene_wash_sink.mp4` | `02_hab1_daily_routines\` | Loop | `6–8 s` | Standing at counter height (~`0.9 m`), rinse hands & splash face | Morning/evening `HYG W` / `HYG E` pods |
| `galley_cook_prep.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Standing at counter height, stirring/plating rations, reach shelf | Galley meal prep (`galley_seat_*`) |
| `dining_sit_eat.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Chair + fork/spoon + mug at table height (~`0.75 m`), 3/4 angle | Crew breakfast / lunch / dinner at Galley table |
| `dining_drink_coffee_stand.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Standing holding coffee mug, unhurried sip + lower mug | Galley coffee fallback when both Hygiene pods are occupied |
| `lounge_sit_watch_tv.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Seated relaxed leaning back slightly, occasional chin rest/chuckle | Evening Rec `TV_MOVIES` & `READING` (`19:15–21:30`) |
| `cards_sit_play_loop.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Chair at table, holding fanned cards in left hand, flicking card out with right | Evening Rec `CARDS` social table (always `>= 2` crew playing together!) |
| `chat_standing_talk.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Standing casual two-hand conversational gesturing | Crew-to-crew & player hab conversations |
| `chat_standing_listen.mp4` | `02_hab1_daily_routines\` | Loop | `8–10 s` | Standing attentive listening, gentle nods & arm fold/unfold | Crew partner listening during social/briefing dialogue |
| `stair_climb_up.mp4` | `01_locomotion_core\` | Loop | `5–7 s` | **High-knee steep 56° ship-ladder climb in place** (hands gripping side rails!) | Hab 1 Living Deck ↔ Basement 56.2° Ship's Stair *(high priority!)* |
| `stair_climb_down.mp4` | `01_locomotion_core\` | Loop | `5–7 s` | **Steep ship-stair descent in place** (hands sliding/gripping rails) | Hab 1 Living Deck ↔ Basement 56.2° Ship's Stair |

---

### Priority 2 — Hab 1 Workstations & ISS Fold-Away Gym (`NOC/SOC`, `B-01`, `B-02`, `MED M-01`, `H1-GYM-01`)
*Drives the daytime 2-floor work shifts and evening 1.5-hour Mars microgravity exercise block in Hab 1 Basement.*

| Exact Filename | Drop Folder (`mocap_raw\...`) | Mode | Target Dur | Props / Setup | Routine / NPCs Using It |
|---|---|---|---:|---|---|
| `noc_sit_hotas_teleop.mp4` | `03_hab1_workstations_gym\` | Loop | `8–10 s` | Chair 3/4 angle, **dual hands gripping imaginary left/right joysticks**, subtle head scans across monitors | **Cal (`bsmt_noc_1`) & Nadya (`bsmt_noc_2`)** flying ISRU excavators & gantry crane! |
| `noc_sit_keyboard_status.mp4` | `03_hab1_workstations_gym\` | Loop | `8–10 s` | Chair at desk height, typing bursts + brief mouse/screen check | NOC ops telemetry, mission logs, comms console *(Mixamo `Typing` also works!)* |
| `shop_stand_workbench_wrench.mp4` | `03_hab1_workstations_gym\` | Loop | `8–10 s` | Standing at bench (~`0.9 m`), turning wrench / inspecting printer nozzle part | **Nadya (`bsmt_fab`)** Fab & Sintering Nozzle Shop |
| `utilities_stand_inspect_gauges.mp4` | `03_hab1_workstations_gym\` | Loop | `8–10 s` | Standing facing wall rack, checking eye-level gauges + twisting a valve/switch | **Mateo (`bsmt_util_w`) & Cal (`bsmt_util_e`)** B-02 ISRU Power & ECLSS |
| `medbay_stand_clipboard_check.mp4` | `03_hab1_workstations_gym\` | Loop | `8–10 s` | Standing holding tablet/clipboard in left hand, tapping/writing with right | **Dr. Samira (`bsmt_med` & `bsmt_med_bench`)** Medbay M-01 & Assay Bench |
| `gym_treadmill_jog_loop.mp4` | `03_hab1_workstations_gym\` | Loop | `6–8 s` | Steady relaxed **jog-in-place** (Mars harness bungee posture, forward gaze) | `bsmt_gym_treadmill` (`H1-GYM-01` active treadmill slot) |
| `gym_cycle_ergometer_loop.mp4` | `03_hab1_workstations_gym\` | Loop | `6–8 s` | Seated on stool/chair, hands on handlebars, steady pedaling cadence | `bsmt_gym_bike` (`H1-GYM-01` active cycle ergometer slot) |
| `gym_resistive_cable_row.mp4` | `03_hab1_workstations_gym\` | Loop | `6–8 s` | Standing/half-squat pulling resistance bar/cables toward chest (ARED style) | `H1-GYM-01` resistive strength station (future crew fitness variety) |

---

### Priority 3 — Wave 2 Hab 2 / Hab 3 Labs & Shared Outpost Loops (`CREW_AND_OUTPOST_BIBLE.md` v0.7)
*Shared across the incoming Ship 4–6 Wave 2 science crew (**Tessa, Henrik, Priya, Mei, Diego, Elena, Kwame, Yuki**) and multi-hab movement.*

| Exact Filename | Drop Folder (`mocap_raw\...`) | Mode | Target Dur | Props / Setup | Routine / NPCs Using It |
|---|---|---|---:|---|---|
| `lab_pipette_bench_work.mp4` | `04_hab2_hab3_labs_social\` | Loop | `8–10 s` | Standing at bench (~`0.9 m`), careful pipetting / nutrient dosing into test vials | Hab 2 Hydroponics & Bio/Chem assay benches (Tessa, Mei, Samira) |
| `lab_microscope_inspect.mp4` | `04_hab2_hab3_labs_social\` | Loop | `6–8 s` | Seated/leaning slightly over bench, adjusting focus knob, peering down | Hab 3 Science Lab & pathology/microbiology bench |
| `lab_tablet_log_standing.mp4` | `04_hab2_hab3_labs_social\` | Loop | `8–10 s` | Standing beside NFT rack, glancing at plants then tapping handheld tablet | Hab 2 NFT/DWC daily EC/pH inspections (Tessa & crew) |
| `eva_suit_check_standing.mp4` | `04_hab2_hab3_labs_social\` | One-shot | `6–8 s` | Standing, checking chest display, testing wrist seals & shoulder mobility | Airlock pre-EVA suit checkout before stepping onto Mars |
| `door_open_pass_through.mp4` | `04_hab2_hab3_labs_social\` | One-shot | `4–5 s` | Right-hand reach to wall keypad/handle at chest height + pause to step through | Sliding hab/airlock door trigger (`door_open` / `door_close`) |
| `carry_crate_walk.mp4` | `01_locomotion_core\` | Loop | `5–7 s` | **Walk-in-place** holding an empty box/crate at waist level with both hands | Cargo transfer between Starship Cargo Pad, Garage, and Hab 1/2/3 |

---

## 4. Fastest Way to Batch-Process Takes Once Recorded

1. Drop one or more recordings into the folders above.
2. Convert any clip into the shared 53-bone animation library (automatically runs contact sheet → Astra 6.3 keyframes → Blender 5.3.1 grounded bake into `crew_shared_anims.glb`):
   ```powershell
   py -3 tools/mocap/video_to_anim.py --video "C:\Users\Samuel\Documents\Mars\Blender Toys\mocap_raw\03_hab1_workstations_gym\noc_sit_hotas_teleop.mp4" --name noc_sit_hotas_teleop --fps 30 --loop
   ```
   *(Omit `--loop` for One-shot clips like `door_open_pass_through`, `sleep_lie_down`, or `eva_suit_check_standing`.)*
3. Inspect immediately on the **Unskinned 53-Bone Skeleton** (and side-by-side on skinned Harlan!) inside our calibrated Review Arena:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target skeleton-review
   ```
