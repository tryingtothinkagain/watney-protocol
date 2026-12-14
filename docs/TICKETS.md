# Ticket board — Watney Protocol

Reconciled against `main` (`c6c2499`) on 2026-12-07 (`D-011`).
Legacy Dec 2 ticket files live in `docs/tickets/` for reference; active work is tracked below.

**Tags:** `alpha` · `meta` · `later` (blocked until M3)

## M0 — Foundation

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| A1 | Clean-slate repo spine | done | Completed Dec 1 |
| A3 | Unified headless test runner + `HOW_TO_RUN` | done | `tools/run_tests.ps1` + `tools/launch.ps1` |
| A4 | Save / Load for `HydroSim` + `MarsClock` | done | `SaveManager` (`v0.3.0-alpha`, Schema v1, `.bak` migration, compatibility badges), Option C Main Menu, `Esc` Pause Menu, bunk auto-save, `test_save_load.gd` |
| A5 | Provenance legend (`docs/PROVENANCE.md`) | done | Restored on `main` |

## M1 — Vertical Slice (Lettuce Lab & Outpost Shell)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| B1 | Time: pause, scale, `MarsClock` (24h37m sol), bunk skip | done | In `mars_clock.gd` + `hydro_sim.gd` |
| B2 | Water + 7-element Hoagland chemistry + conservation | done | In `hydro_sim.gd` + `test_hydro_sim.gd` |
| B5 | Crop model v0: Waldmann's Green butterhead lettuce | done | In `hydro_sim.gd` |
| C1 | Outpost shell: H1–H3 CHAPEA habs, tunnels, airlocks, MEP | done | In `site_builder.gd` + `hab_utilities_builder.gd` |
| C5 | Instruments: drifting handheld/inline EC & pH probes + calibration | done | In `hydro_sim.gd` + `hydro_hud.gd` |
| D6 | Bunk skip + alert interrupts + pump/chemistry failure modes | done | In `hydro_sim.gd` |

## M2 — Playability, Lab Loop & Base Life (Current Focus)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| H1 | **Hydroponics playability & interaction polish** | done | Desk PC, direct fills, build catalog + full-mesh ghosts, plain-English 4-head doser, TIST SOPs |
| B3 | Modular NFT racks, reservoirs, 4-head peristaltic doser, germination + autoclave | done | Implemented on `main` |
| N1 | **Integrate NPC branch (`110cf09`) into `main`** | todo | Tessa rig + CMU mocap + morning routine (`site_builder.gd`, `slide_door.gd` merge) |
| N2 | Flesh out crew NPCs across H2 (4 crew) & base routines | todo | Follows `N1` |
| L1 | **General lighting quality + efficiency pass** | done | 1440p/144Hz perf pass (8192 shadow atlas, mirror floor gating, physics interp, CSM & per-hab culling) + zero exterior night light leaks |
| B4 | Power & consumables budget accounting across lab/hab | todo | Tie into resupply pressure |
| B6 | **Second crop: Dwarf Tomato + DWC / Dutch Bucket** | done | Red Robin Dwarf Tomato, 20L/40L DWC buckets, Blossom-End Rot & NFT root clogging |
| B7 | **Third crop: Potato + Air-Gap DWC** | done | Norland Potato, 14L/28L amber air-gap ring, tuber submersion lenticel hypoxia / soft rot |
| C6 | Readable plant visuals across growth stages & crops | todo | Refine beyond current lettuce stand-ins |
| D7 | Blueprints / equipment requisitions with real costs | todo | After `H1` |

## M3 — Alpha: Arrival → Next Earth Shipment (~2 Years)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| D1 | **TIST Lab Procedures / Protocols UI** (Lab PC + live desk monitor) | done | Texas Institute for Science and Technology SOP-101..202 (`D-015`) |
| D2 | Onboarding procedures & incentive structure (director-shaped) | todo | Needs director discussion on rewards + non-lab activities |
| N3 | Casual crew NPC requests (fresh produce / galley feedback) | todo | Follows `N2` |
| E4 | Arrival + next-shipment (~26-month) calendar note | todo | |
| S1 | Pre-resupply pressure & downtime/base-life design | todo | Ask director |

## Later (do not start until M3 accepted)

| ID | Title | Status | Notes |
|----|-------|--------|-------|
| N4 | **Dynamic NPC cooking using player-supplied harvests** | later | Director note (`D-017`) — sophisticated routine integration |
| F1 | Deep automation programming | later | |
| F4 | Earth-tension / politics meter | later | |
| F6 | Genetics | later | |
| F7 | Multi-colony | later | |
| B8 | **Duckweed (*Lemna* / *Wolffia*) Greywater Biofilter (`Act II`)** | later | Mechanism, failure modes & unit economics spec in `docs/design/DUCKWEED_GREYWATER_NOTE.md` (no models/code yet) |
