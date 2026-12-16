# Roadmap — Watney Protocol (clean slate)

Updated 2026-12-01 after archive + reset. Prior attempts live in
`Documents\Mars\Watney-Protocol_archive_2026-12-01` (local only).

## Goal

Make the **pre-resupply years** on Mars feel real and playable: a small-lab agronomy loop where experiments, time, matter, energy, and Earth-import scarcity matter—so the later "feed a planet / politics" fantasy has a foundation worth building on.

**Alpha success:** a compelling first-person lab covering roughly **arrival → next Earth shipment** (~2 years game-time), not a decades epic.

## Direction (confirmed)

| Topic | Choice |
|-------|--------|
| Engine | Godot 4 (Unity not chosen) |
| Camera | First-person |
| Subject | Mars agronomy / crop systems |
| Title | Watney Protocol (working) |
| First ship target | Small-lab Alpha; first two years dialed in |
| Research library | Kept in-repo under `research/` |

## Open direction (ask the director — do not invent)

Agents and leads must **stop and ask** before locking these:

- Exact arrival date / next-shipment calendar assumptions
- Habitat look & feel (aesthetic references, how "ISS-rugged" vs cozy)
- How harsh early scarcity should feel in the first hours of play
- Crop set for Alpha beyond a minimal teaching set
- Tone of crew / university / command (how much story vs pure systems)
- Whether bunk time-skip is the primary anti-downtime tool (recommended) or something else
- Any reuse of archive code/assets (default: **no**, unless director says yes)

## Assumptions (working, reversible)

- Windows-first Alpha.
- Honest scientific placeholders OK if tagged (measured / fitted / assumed).
- Authoritative Sim + ledger; FP world is presentation + commands.
- No colony politics, genetics program, or multi-settlement logistics in Alpha.
- Downtime is solved with scheduling + bunk skip + overlapping experiments + alerts—not chores.

## Risks

| Risk | Mitigation |
|------|------------|
| Rebuilding the old kitchen-sink scope | Alpha gate = pre-resupply lab only |
| Agents deciding creative tone alone | Mandatory director consult (`AGENT_GUIDE`) |
| Accuracy paralysis | Playable provisional models first |
| Empty "watch plants" loop | Design time-skip + experiment overlap early; playtest with director |

## Milestones

### M0 — Clean foundation
Repo, Godot project, Sim contract stub, tests harness, ticket board.

### M1 — Vertical slice
Walk lab → place/grow one crop path → measure → harvest with ledger → save/load → bunk skip with an alert.

### M2 — Lab loop (year-scale ready)
Multi-tray, reservoirs, instruments, schedules, inventories (water/power/nutrients), blueprints.

### M3 — Alpha: arrival → next shipment
Tutorial/onboarding, pre-resupply pressure, shipment calendar beats, open lab mastery. **Creative signoff required.**

### M4+ — Post-Alpha (forbidden until M3 accepted)
Automation depth, staff, modules, import-politics, multi-colony, genetics, and Act II bioregenerative utilities (e.g., **Duckweed Greywater Biofilter** — mechanism & pricing note in `docs/design/DUCKWEED_GREYWATER_NOTE.md`).

#### Low-Priority Polish Backlog (M4+ / Post-M3)
- **Working `LAND-STARSHIP-01` Cargo/Crew Elevator & Walkable Payload/Hab Interior Inspection (`D-030`):** Functional winch-cable crew/cargo lift descending from `VEH-SS-05`'s upper airlock hatch down to the ICON Project Olympus Pad apron, allowing the player to ride up and walk through the stripped-out Ship 5 transit cabin / payload bay decks.
- **CC5 / UE 5.6+ MetaHuman Harlan Hero Head Look-Dev Gate (`D-032` — Paused / Future Visual Polish):** Intentionally paused to prioritize core gameplay loop, Martian unit-economics pressure, and placeholder-NPC interactivity first. Full engine & character-head evaluation archived in conversation report; **Godot 4.8 remains strictly locked through Alpha (M1–M3)**.

## Archive note

Do not copy old `game/` or design markdown from the archive unless the director approves a specific file.