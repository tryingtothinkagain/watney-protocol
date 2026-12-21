# Ticket board — Watney Protocol

Reconciled against `main` on 2026-12-20 (`D-037`–`D-040`).
Legacy Dec 2 ticket files live in `docs/tickets/` for reference; active work is tracked below.

**Tags:** `alpha` · `meta` · `later` (blocked until M3)

## M0 — Foundation

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| A1 | Clean-slate repo spine | done | Completed Dec 1 |
| A3 | Unified headless test runner + `HOW_TO_RUN` | done | `tools/run_tests.ps1` + `tools/launch.ps1` |
| A4 | Save / Load for `HydroSim` + `MarsClock` + `MartianEconomy` | done | `SaveManager` (`v0.3.0-alpha`, Schema v1, `.bak` migration, compatibility badges), Option C Main Menu, `Esc` Pause Menu, bunk auto-save, `test_save_load.gd` |
| A5 | Provenance legend (`docs/PROVENANCE.md`) | done | Restored on `main` |

## M1 — Vertical Slice (Lettuce Lab & Outpost Shell)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| B1 | Time: pause, scale, `MarsClock` (24h37m sol), bunk skip | done | In `mars_clock.gd` + `hydro_sim.gd` |
| B2 | Water + 7-element Hoagland chemistry + conservation | done | In `hydro_sim.gd` + `test_hydro_sim.gd` |
| B5 | Crop model v0: Waldmann's Green butterhead lettuce | done | In `hydro_sim.gd` |
| C1 | Outpost shell: H1–H3 CHAPEA habs, tunnels, airlocks, MEP | done | In `site_builder.gd` + `hab_utilities_builder.gd` + Airlock Rev 2.0 |
| C5 | Instruments: drifting handheld/inline EC & pH probes + calibration | done | In `hydro_sim.gd` + `hydro_hud.gd` |
| D6 | Bunk skip + alert interrupts + pump/chemistry failure modes | done | In `hydro_sim.gd` |

## M2 — Playability, Lab Loop & Base Life

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| H1 | **Hydroponics playability & interaction polish** | done | Desk PC, direct fills, build catalog + cached full-mesh ghosts, O(1) incremental mounting, plain-English 4-head doser, TIST SOPs |
| B3 | Modular NFT racks (1/2/3-tier), reservoirs, 4-head peristaltic doser, germination + autoclave | done | Implemented on `main` |
| N1 | **Articulated crew rigs & Pipeline B skeleton review** | done | `11` individualized articulated crew puppets (`articulated_crew_puppet.gd`) + Pipeline B mocap sandbox (`test_skeleton_review.gd`) |
| N2 | **Full 11-crew base routines across H1–H3** | done | Real hygiene/toilet/post-gym & post-kiln showers, rotating galley cook/dish rosters, multi-station workdays, 3-window gym, Sol-7 rest/Earth-mail (`hab1_crew_routines.gd`, `0.20 ms` CPU) |
| L1 | **General lighting, indoor & outdoor 144 Hz perf pass** | done | Sealed-hab PVS culling, zero-lag 144 Hz camera look, O(1) Mini-DWC build mounting, outdoor directional shadow & rock LOD pass |
| B4 | **Power, unit economics & consumables accounting across lab/hab** | done | `MartianEconomy` (Cal ROSA TOU, Mateo airlock gas billing, Kwame→Mei→Tessa Basalt Wool, Keiko Mineral-Tea, Lukas dust/SPE storms, Sol-60 cutoff) |
| B6 | **Second crop: Dwarf Tomato + DWC / Dutch Bucket** | done | Red Robin Dwarf Tomato, 20L/40L DWC buckets, Blossom-End Rot & NFT root clogging |
| B7 | **Third crop: Potato + Air-Gap DWC** | done | Norland Potato, 14L/28L amber air-gap ring, tuber submersion lenticel hypoxia / soft rot |
| C6 | **Readable mid & mature plant visuals + stress/deficiency cues** | done | Ruffled butterhead lettuce rosettes, fruiting cherry tomatoes, visible Norland air-gap tubers + tipburn, BER, chlorosis & hypoxia cues (`hydro_mesh_factory.gd`) |
| D7 | **`SHIP-06` equipment & consumables requisition cart** | done | 10-item Lab PC requisition cart with cash & kg cap + Sol 480 hard manifest lock (`martian_economy.gd`, `hydro_hud.gd`) |

## M3 — Alpha: Arrival → Next Earth Shipment (~2 Years)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| D1 | **TIST Lab Procedures / Protocols UI** (Lab PC + live desk monitor) | done | Texas Institute for Science and Technology SOP-101..202 (`D-015`) |
| D2 | **Onboarding: Pad 2 `MOB-SEV-01` shuttle, guided `H2` tour & First Sprout TIST milestone** | done | Restored Pad 1/2 baffled berm exit chicane, pressurized `SEV-1` Pad 2 → `H2` shuttle, Tessa `H2` Berth 4 + Lab tour, formal TIST First Sprout press grant + crew doorway gathering (`D-039`, `D-040`) |
| N3 | **Named crew produce requests & galley feedback** | done | Mateo, Tessa (updates live H2 Whiteboard), Samira, & Elena fresh harvest requests rewarding credits + `SHIP-06` kg quota |
| E4 | **26-month arrival → `SHIP-06` synodic calendar** | done | Visual Sol 1 → Sol 60 → Sol 480 → Sol 668 timeline bar & milestone badges in Lab PC |
| S1 | **Pre-resupply pressure & EDL crumbled-plug scarcity dial** | done | Sol 1 Cargo Bay 2 EDL fault (`45/90` plugs lost → finite mid-game runway) + Sol 60 cutoff & Sol 480 lock (`D-039`) |
| A6 | **NASA-STD-3001 diegetic 3D point-source audio & silent main menu** | done | `27` broadband-natural WAVs (`5.99 MB`), silent Main Menu (hopeful/minimalist orchestral score queued later), quiet commons, O(1) slab/door occlusion (`D-037`) |

## Later (do not start until M3 accepted)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| N4 | **Dynamic NPC cooking using player-supplied harvests** | later | Director note (`D-017`) — sophisticated routine integration |
| F1 | Deep automation programming | later | |
| F4 | Earth-tension / politics meter | later | |
| F6 | Genetics | later | |
| F7 | Multi-colony | later | |
| B8 | **Duckweed (*Lemna* / *Wolffia*) Greywater Biofilter (`Act II`)** | later | Mechanism, failure modes & unit economics spec in `docs/design/DUCKWEED_GREYWATER_NOTE.md` (no models/code yet) |
