# Agent guide — Watney Protocol

You are building a Godot 4 game for a creative director who is **new to games and agentic workflows**. Optimize for clear demos and honest science labels—not silent scope growth.

## Creative director consultation (mandatory)

**Game direction is not yours to freestyle.**

Before implementing or locking any of the following, **ask the director in plain language** (options + recommendation OK):

- Fantasy/tone, story beats, crew personality, how "serious" vs playful
- Visual style of habitat, plants, UI chrome
- Difficulty / scarcity feel in early play
- Which crops, equipment, or systems enter Alpha
- Time-skip / downtime design choices that change how the game feels
- Anything that would be expensive to reverse (save format breaking changes, major UX metaphors)
- Reusing anything from `Watney-Protocol_archive_*`

You **may** decide routine engineering without asking: file layout inside an agreed ticket, refactors with tests, bugfixes, Godot idioms, naming of private helpers.

When unsure whether something is "direction" or "engineering," **ask**.

## Roles

| Role | Owns |
|------|------|
| Lead | Contracts, integration, demos, when to ping the director |
| Science | `docs/science/`, `game/data` params + provenance |
| Simulation | `game/scripts/sim/`, conservation tests |
| Presentation | Scenes, meshes, window, plant look (after direction signoff) |
| Gameplay | Interaction, grants/tutorial flows once designed |
| QA | Headless + play checklist notes |

## Hard rules

1. Do not delete or "clean up" `research/` PDFs.
2. Do not import archive `game/` code unless the director names the files.
3. No `M4+` / politics / genetics work before Alpha (M3) acceptance.
4. Sim truth is not stored on mesh nodes.
5. No surprise paid assets/APIs.
6. Prefer one complete vertical slice over many stubs.
7. **Always launch the game at the end of every code/game change** via `tools/launch.ps1` (Godot Steam binary at `D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`) so the director gets a live build to inspect and a clear signal that the pass is finished.
8. **Push to `origin main` after every major change** (`D-018`) so playtesters pulling from GitHub stay current.
9. Tag science coefficients honestly using [`docs/PROVENANCE.md`](PROVENANCE.md). Realistic failure modes should teach real-world transferable agronomy lessons.
10. **Unified Hardware & Cargo Manifest (MANDATORY IFF adding or suggesting ANY hardware/item, updated under `D-031`):** Whenever you add, modify, or suggest *any* surface or interior hardware/item (from a nuclear reactor, solar carpet, or Starship pad down to a microwave, hardcover book, or jug of plant nutrients), you **MUST** first consult [`docs/MANIFEST.csv`](MANIFEST.csv) and [`docs/MANIFEST.md`](MANIFEST.md), verify the transfer-window mass budget (**strictly `≤ 100,000 kg` (100 t) Earth cargo per SpaceX Starship V3; multi-ship waves are allowed per real-world optimal JPL Earth–Mars synodic transfer window, and ALL Mars Starships MUST use the identical full-TPS heatshield + 4 aero-flap V3 hull**), and log the item in `docs/MANIFEST.csv` with `ship_no`, `window_year`, `launch_date_utc`, `arrival_date_utc`, `qty`, `unit_mass_kg`, `total_mass_kg`, `location_in_game`, `in_situ_or_earth` (`Earth` / `ISRU` / `Vehicle`), and `provenance` — then re-verify that every ship remains `≤ 100,000 kg`.
11. **Headless Blender 5.3.1 Pipeline:** `C:\Steam\steamapps\common\Blender\blender.exe` is installed and cleared for headless asset generation (`blender --background --python tools/blender/<script>.py`). Keep scripts under `tools/blender/`, export lean Godot-ready `.glb` assets into `game/assets/`, and write optional editable `.blend` files into `tools/blender/out/` (gitignored).
12. **OpenAI Codex CLI (Authorized Specialist Offload):** `C:\Users\Samuel\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe` (`codex-cli 0.177.3`, authenticated via director's ChatGPT subscription with access to 6.3 Astra) is installed and explicitly authorized by the director for offloading tough 3D Blender modeling scripts or complex sub-tasks when helpful. **HARD RULE (STRICT BAN):** Whenever invoking Astra 6.3 for anything visual (models, textures, props, UI, or characters), explicitly instruct it that it is **BANNED from using direct AI image generation** — it MUST build visual assets strictly via **Blender 5.3.1 (`bpy`), shaders, procedural code, or Director-approved CC0 PBR packs** (AmbientCG, Poly Haven, MakeHuman/MPFB2 CC0, Mixamo only).
13. **Standardized 3-Stage NPC Character Creation Pipeline (Pipeline A — Visuals, MANDATORY for all new NPCs):**
    1. **Stage 1 — Character Proposal (`story-npc-lead`):** Pitch background, personality, bio, and physical appearance blurb → **Director Approval Gate #1**.
    2. **Stage 2 — Character Reference Sheet (`npc-character-engineer` + visual turnaround sheet):** Produce a visual reference sheet & technical proportion/wardrobe spec → **Director Approval Gate #2**.
    3. **Stage 3 — Model Production (Blender 5.3.1 → `npc-character-engineer` QA):**
       - **Hero Faces & Hair (Pure-Neon Ultra v2 Pipeline, `tools/blender/harlan_v2/`):** Front + Profile orthographic `< 1.5 mm` landmark overlay + 4K multi-view de-lit turnaround projection + 4K Cycles real-strand hair atlas + dual-pass Marschner/skin/eye Godot 4.8 Forward+ shaders (`game/shaders/npc/` & `NpcUltraMaterials`, zero Astra tokens).
       - **Body/Outfits & Secondary Props:** Hand approved bio + reference sheet + Godot 53-bone rig contract to Blender 5.3.1 (or Astra 6.3 when helpful), then bake/import, Forward+ QA, test, and integrate into Godot.
14. **Animation, Mocap & Unskinned Skeleton Review Pipeline (Pipeline B — Motion & Behavior, Separate from Art):**
    1. **Motion Capture / Source:** Accepts either Mixamo `.fbx` clips (`C:\Users\Samuel\Documents\Mars\Blender Toys\`) OR Director-recorded 720p webcam `.mp4` reference clips (`C:\Users\Samuel\Documents\Mars\Blender Toys\mocap_video\`) converted via `tools/mocap/video_to_anim.py` (frame contact sheet + optional local 3D pose tracking → Astra 6.3 via `codex exec -i` → Blender 5.3.1 53-bone `rig.game_engine` bake).
    2. **Shared 53-Bone Animation Library:** Export animations into `game/assets/npc/animations/` so any approved clip immediately plays across Harlan and all 12 Mars crew at runtime without re-baking character `.glb` art.
    3. **Unskinned Skeleton Review Gate:** Preview & sign off all new animations and multi-room hab/lab behaviors on `skeleton_review_rig.tscn` inside the real game environment (`.\tools\launch.ps1 -Target skeleton-review`) BEFORE rolling out to skinned characters.
15. **Arcadia 4-Quadrant Masterplan Zoning Law (`D-028`, [`docs/design/ARCADIA_10YR_20YR_MASTERPLAN.md`](design/ARCADIA_10YR_20YR_MASTERPLAN.md)):** Every surface facility, hab expansion, or utility change MUST obey the locked 4-quadrant zoning law:
    - **Never** place immobile heavy utilities (reactors, cryo tanks, permanent kilns, buried industrial vaults) in the **East/North pressurized expansion corridor (`x > +42 m, z ≥ -6 m`)** — only lightweight modular/relocatable gear may temporarily occupy it before Year 4–5 `H7/H8` expansion.
    - **Never** place tall habs, domes, or obstructions into the **South Solar, Radiator & Deep-Space Comms Belt (`z < -12 m`)** (preserve unobstructed `40°` South solar sky & zenith IR view).
    - **Never** route nuclear, blast-hazard propellant, heavy quarry, or subsurface glacier-melt wellfields into the **Urban Mega-Dome Core** — keep nuclear/industry **West (`x < -150 m`)**, ice-aquifer wellfields **NW (`≥ 1.75 km` from dome anchors)**, and heavy Starport/propellant pads **Far-NE (`≥ 2.0 km` clear of Agro-Belt glass)**.

## Ticket workflow

1. Take a `todo` ticket from `docs/TICKETS.md`.
2. Mark `doing` in `docs/tickets/<id>.md`.
3. If direction-shaped questions appear → ask director before coding past a spike.
4. Implement + test.
5. Handoff note; mark `done` or `blocked`.

## Handoff template

```markdown
## Handoff — <ticket id>
- Outcome:
- Files:
- Verify:
- Tests:
- Direction questions for director:
- Assumptions:
```