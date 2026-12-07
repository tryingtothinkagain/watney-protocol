# Decisions log

Append-only. Date every entry. Creative director can reverse any decision.

## 2026-12-01 — Clean slate

- **D-001** Archive prior tree to `Watney-Protocol_archive_2026-12-01`; reset working repo + GitHub history.
- **D-002** Keep folder name `Watney-Protocol` and working title.
- **D-003** Engine remains Godot 4 (Unity declined for now).
- **D-004** Alpha scope = small-lab play covering arrival → next Earth shipment (~2 years), not decades.
- **D-005** Copy `research/` into clean repo; do not auto-reuse old `game/` code.
- **D-006** Agents must consult the director on game direction (see `AGENT_GUIDE.md`).

## 2026-12-02 to 2026-12-06 — Base & Hydroponics Vertical Slice (reconciled on `main`)

- **D-007** Teaching crop for M1 vertical slice is **Waldmann's Green butterhead lettuce**; early provisioning uses generous tutorial stocks (realistic for a funded research mission).
- **D-008** Anti-downtime baseline for M1 is **bunk time-skip + alert interrupts**, backed by a live 24h 37m Martian day/night cycle (`mars_clock.gd`).
- **D-009** Outpost site architecture locked to **three 2-story CHAPEA-inspired lavacrete habs (`H1`, `H2 Player`, `H3`)** connected by **pressurized circular Martian-brick basement tunnels**, with functional EVA airlocks, living deck (4 berths + back-to-back hygiene pods + open common), and basement labs (`docs/art/HAB_PROGRAM.md`).
- **D-010** Authoritative hydroponics simulation lives in `game/scripts/hydro/hydro_sim.gd` (7-element modified 1/2-strength Hoagland chemistry, hexagonal 3-channel NFT racks, linear LED PPFD, probe drift & calibration, 4-head rule-based peristaltic doser, germination baths, tracked rockwool + steam autoclave).

## 2026-12-07 — Antigravity PM Handoff & Next Direction

- **D-011** `main` (`c6c2499`) is the single source of truth; early Dec 2 ticket branches (`A2`–`A5`, `B1`/`B2`/`B5`, `C5`, `D6`, `E1`) are retired (preserving provenance rules and keeping Save/Load + unified test runner on the active backlog).
- **D-012** Active NPC work (`npc/natural-walking-animation` / `npc/morning-routine-test` at `110cf09`, incorporating `npc/character-visuals`) is preserved for upcoming integration into `main`.
- **D-013** **Inspection launch rule:** Pull up the game in Godot (`tools/launch.ps1`) at the end of every game/code change so the director can inspect immediately and know the pass is complete.
- **D-014** **Near-term focus:** Hydroponics playability & interaction polish first, alongside fleshing out/integrating crew NPCs.
- **D-015** **Early-game framing (working direction):** **Texas Institute for Science and Technology (TIST)** is the sponsoring university issuing early-game **lab procedures / research protocols** and tips (incentive structure + non-lab activities still open for director discussion). Casual crew NPC requests follow once NPCs are live.
- **D-016** **Secondary & tertiary crops + realistic failure modes:** **Dwarf Tomato** (second crop; great fit for **DWC / Dutch bucket**) and **Potato** (third crop; realistic tuber-zone physics — e.g., **air-gap DWC / Kratky**, **aeroponics**, or **inert substrate** where submerging tubers causes lenticel hypertrophy / soft rot). Lessons learned in-game should transfer directly to real-world hydroponics.
- **D-017** **Long-term NPC goal (post-M3 / late build):** As NPC routines mature, crew members will dynamically incorporate whatever crops/harvests the player makes available into their cooking routines.
- **D-018** **GitHub push rule (early Alpha):** Push to `origin main` (`https://github.com/tryingtothinkagain/watney-protocol`) after every major change so playtesters pulling from GitHub always get the latest build. Experimental branches come later once Alpha stabilizes.
- **D-019** **Martian Sol time-skips:** All bunk time-skips use **Sol multiples** (`+¼ Sol`, `+1 Sol`, `+3 Sols`, `+7 Sols`, where 1 Sol = 24h 37m = 1477 min) rather than Earth hours.
