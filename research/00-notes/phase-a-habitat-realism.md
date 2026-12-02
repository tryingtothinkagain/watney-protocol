# Phase A habitat realism (what the shell is allowed to show)

**Date:** 2026-11-01
**Author:** S11 habitat science consultant
**Status:** Habitat-realism note only. No code, JSON, parameters, Godot, brief, catalog, or decision edits. Does not reopen D-015. Does not withdraw D-014. Does not retune RUE. Does not invent the unfinished executive sentence that stops at “Make sure your scientific”.
**Authority:** `docs/decisions/D-016-habitat-first.md`; S8 `research/00-notes/phase-a-facility-architecture.md`; cabin boundary in `research/00-notes/phase-a-conservation-review.md` §4; `docs/art/EARLY_DIRECTION.md` §2 obey/refuse. Wheeler 2020 TM passages already quoted in those notes (PDF pp. 6–8, 12). NASA 2024 Moon to Mars Initial Surface Habitat as already cited there (FN-H-101 L).

D-016: the playable game is someone growing crops inside a Martian habitat that is convincingly real. A correct lettuce number in a bare grey box is not that game. The shell, the deck, the light, and the equipment have to read as a place a person could be standing on Mars. Plant meshes may remain stand-ins. The habitat shell may not remain an unarticulated box.

Until the executive finishes the sentence that stops at “Make sure your scientific”, habitat work does not add new biology, does not retune RUE, and still goes through the science notes before a claim about the cabin is drawn as fact. This note is that science pass for the **shell**. Bench meters stay S8. Growth stays the tended lettuce series.

Classes below are **NASA-design-value** (BPC operating / packing / lighting preference, or NASA architecture language already in the library), **acceptable-for-phase-A** (S3 cabin boundary), or **approximation** (demonstration hall, porthole size, presentation lamp type).

---

## 1. Answers

### 1.1 Physical facts the shell must communicate

Five facts, in this order. If the picture loses one of them, it is not a realistic early Mars crop habitat even if the lettuce mass is right.

**1. Pressure vessel.** The player is inside a sealed can, not a warehouse and not a glasshouse. Wheeler 2020 introduction (PDF p. 6), already the S3 / EARLY_DIRECTION cabin rule:

> Because of the harsh external environment of space, any crop production systems for life support would have to be carried out inside protected, controlled environments…

The BPC itself was a retired hypobaric **test chamber**, doors closed, leakage 5–10% vol/day (Wheeler TM p. 7; S3 §4). That is closed-cabin architecture, not a picture of a hissing hatch or a leak to Mars. NASA’s 2024 Moon to Mars Architecture Executive Overview treats the Initial Surface Habitat as a pressurized habitable **element** (FN-H-101 L), one system among cargo landers and surface power, not a dome on the regolith (EARLY_DIRECTION §2). Shell cues that communicate this without new biology: opaque bulkheads, structural ribs, a hatch with a lintel, kick plates, matte cabin greys, thickness at every opening. Empty floor is still a deck inside the can.

**2. Earth-normal cabin air.** The volume the plants and the walker share is a pressurized Earth-normal cabin: setpoint temperature, setpoint humidity, ideal-gas CO2 ppm (S3 §4; physiology note Habitat section). Phase A `EnvironmentState` pressure is ~101 kPa so `co2_ppm` is an ideal-gas mole fraction, not a claim that a future Mars greenhouse must be 1 atm. Open Mars is the wrong boundary: ~0.6 kPa, CO2-dominated, negligible O2, no stable liquid root-zone. There is no hypobaric, low-g, or 96% CO2 Mars-atmosphere physiology in the cultivar file. The shell must not dress the room as if that lethal air were the crop atmosphere.

**3. Light-controlled crop volume.** This is a dedicated growth cabin, not a rack sharing crew-quarters daylight (S8 §1.1). Crop PAR is the LED canopy over the tray (Wheeler 2020 lighting section, PDF p. 12: LEDs preferred for space; BPC hardware itself was 96 × 400 W HPS/MH). The BPC was a closed chamber, not a greenhouse (EARLY_DIRECTION §5 Q2; Wheeler TM p. 7). Habitat work lights exist so a person can walk. They are not the photoperiod.

**4. Pump and reservoir outside the planted volume.** Wheeler TM p. 7, already quoted in S8 and EARLY_DIRECTION: one circulating pump and one reservoir per shelf, located **outside of the chamber**, gravity return, headspace vented back. D-013 translation for this module: a **service nook of the same module**, still in frame. Not under the plants. Not inside the channel. Not a flooded tray. A separate BPC-scale service gallery is a later chamber problem, not a reason to hide the hardware.

**5. Plants inside.** D-015 / D-016: plants are not grown in the open and not in regolith. They occupy the NFT bench in this cabin. Three plants on ~0.156 m² at BPC packing (S8 table; chemistry note §4). The walker stands in the same pressurized volume. Nothing green lives on the sill, the deck dirt, or the far side of the glass.

### 1.2 Viewport: what it may show, and what it must not do

**May show.** Mars outside, through a sealed pane. D-015 already allows a wall viewport. D-013: a window is not required; if a porthole is added, it is not the air the plants breathe. EARLY_DIRECTION option B: “Mars, if present at all, is a porthole, not the atmosphere the plants breathe.” D-016: it is a window, not the grow light. A rust-colored emissive plane, or a still of surface behind glass, is set dressing for “this can is on Mars.”

**Must not do.**

- **Not a solar greenhouse.** Do not enlarge the pane into a glass wall, a roof, or a bay that admits sunlight as crop light. The growing volume is opaque and light-controlled.
- **Not crop PAR.** The pane must not light the canopy. Habitat work lights must not wash the bench as if they were the crop lamps. Photoperiod is the LED bar over the tray.
- **Not a leak to Mars atmosphere.** The frame is a pressure window. It is not an opening, a cracked seal, or a shared gas volume with ~0.6 kPa CO2-dominated air (S3 §4). Plants on the sill, dust blowing in, or “fresh Mars air” for the crop are the same error.

Stand-in measured from `game/facility.gd` (read-only): Mars-colored pane **1.8 m × 0.95 m** on the far wall. That is already a picture window. Habitat realism may **shrink** it toward porthole language. It may not grow it. No NASA porthole meter is in this library (`approximation`, set dressing).

### 1.3 Short build list (Godot artist, no new biology)

S8 owns tray, pitch, film, lamp-to-tray, and sump litres. This list is the **shell**. Keep the walkable hall. Do not rebuild it as the 3.7 m × 4.3 m BPC cylinder. Do not fill it with 64 trays.

1. **Shell cues.** Keep and strengthen the pressure-vessel language already in the stand-in: opaque bulkheads, vertical ribs, hatch with lintel, kick plates, matte greys. The envelope must read as a sealed can a person is standing in. Do not strip it back to six unarticulated boxes. Do not add an exterior hull, lander, skybox, or airlock CAD — those are not in this science pass.

2. **Deck.** Keep the demonstration hall **16 m × 7 m × 3.2 m** (`approximation`, D-015 walk-through; S8 §2.3). Floor is imported cabin deck, not regolith, not lawn. Four pads stay dull floor markers; empty pads are honest capital. Do not dress unused floor with fake NFT channels. Do not copy the measured BPC cylinder (3.7 m diameter × 4.3 m high, 20 m² crop, Wheeler TM p. 7) as this module’s mesh.

3. **Porthole.** One sealed pane on the far wall, framed. Mars outside, plants inside. Smaller is more honest than the current 1.8 m glass. Do not add extra windows. Do not put plants on the sill. The glass does not emit.

4. **Lighting split.** Two systems, both visible, not interchangeable.
   - **Cabin work light:** cool ceiling strips plus a dim directional fill so the walker can see the deck and the hatch. Earth-normal interior, not a black void, not a sun.
   - **Bench LED canopy:** pink horticultural bar over the planted length only (Wheeler prefers LEDs for space, TM p. 12; kernel does not model lamp type — presentation choice, same as S8/A2). This is crop PAR. Dim the hall until a planted bench reads “under lamps.”
   - Viewport is not a key light. No sun through a glass roof.

5. **Equipment in the same volume, outside the planted patch.** Pump and reservoir stay in the aisle-visible service nook of that bench (S8 §1.3; D-013). Plants stay on the film. Do not move either set.

6. **Occupancy.** At most four three-plant lettuce benches of the same tended series. Empty floor is correct. Filling 64 trays with plants we do not simulate is the option-C lie (EARLY_DIRECTION §2).

7. **Stand-ins allowed; unarticulated box not.** Plant meshes may wait on a phenotype pass (D-016). The shell, deck, porthole, and lighting split may not.

Do not retune RUE, `footprint_m2`, or the 2.35 g m⁻² day⁻¹ structural rate. Do not open tomato. Do not author a second growth record.

### 1.4 Explicit refuse list

Same obey/refuse list as EARLY_DIRECTION §2, plus D-014, D-015, and D-016:

- **Open air.** Not an open-air greenhouse. Not ambient Mars.
- **Regolith beds.** Not lettuce on bare regolith. Not dirt on the cabin deck as a growing medium.
- **A dome city.** Habitat is a pressurized element, not a glass city (NASA 2024 Moon to Mars overview; EARLY_DIRECTION §2).
- **Photoreal Mars as the air the plants breathe.** A porthole may show the surface. A skybox, dust storm, or cinematic exterior used as the room’s atmosphere is refused. Photoreal Mars cinematic as the first picture is refused (EARLY_DIRECTION §2).
- **Tomato.** D-014 stands. No dwarf tomato, no DWC fruit rig, no six-plant Phase B scene.
- **A second growth formula.** D-015 / D-016: Godot does not invent one. Benches play the existing tended series. Do not retune RUE.

Also do not show: a spreadsheet with no equipment; 64 occupied trays; a crew-quarters rack sharing galley daylight; Cornell floating pond in place of NFT film; plants moved outside.

---

## 2. Numbers the shell is allowed to lean on

### 2.1 Cabin boundary (do not draw a different atmosphere)

| Piece | Phase A meaning | Class | Not a claim |
| --- | --- | --- | --- |
| Pressure ~101 kPa | Ideal-gas moles for `co2_ppm` | acceptable-for-phase-A (S3 §4) | Future Mars greenhouses must be 1 atm |
| Temperature setpoint | Commanded T; BPC lettuce 23 °C | NASA-design-value (physiology / chemistry notes) | Cabin air uncoupled from lamp heat is already a labeled split, not a picture of HVAC |
| Humidity setpoint | VPD from setpoint RH; transpiration posts to condensate | acceptable-for-phase-A | RH emerges from a chiller model |
| Ideal-gas CO2 ppm | Well-mixed volume | acceptable-for-phase-A | Instant mixing of a large habitat; 400 ppm as the NASA point. BPC used 1000–1200 ppm in the light |
| Habitat clock | Earth hours | contract | A sol, or 24.7 h days |
| Open Mars ~0.6 kPa, CO2-dominated | Lethal; wrong boundary | S3 §4 | “More Martian” air for the crop |

### 2.2 Chamber versus this hall

| Quantity | Value | Class | Use on this shell |
| --- | --- | --- | --- |
| BPC cylinder | 3.7 m diameter × 4.3 m high | measured (Wheeler TM p. 7) | Context only. Do not rebuild the walkable hall as this mesh. |
| BPC crop area | 20 m², 64 trays, four 5 m² shelves | NASA-design-value | Do not fill. Empty pads are honest. |
| Pump / reservoir | Outside the growing volume; one pair per loop | NASA-design-value | Service nook of **this** module (D-013) |
| Lighting for a space picture | LEDs preferred, operating life >50,000 h | NASA-design-value (TM p. 12) | Bench canopy. Not cabin strips. |
| BPC lighting hardware | 96 × 400 W HPS/MH | measured-system | Do not copy as this cabin’s ceiling |
| ISH | Pressurized habitable element FN-H-101 L | NASA 2024 architecture language | Not a dome. Not an ISH CAD set for this demo hall. |
| Demonstration hall | 16 m × 7 m × 3.2 m | approximation (stand-in) | Keep walkable. Articulate as a vessel. Do not fill. |
| Far-wall pane | 1.8 m × 0.95 m now | approximation | May shrink toward a porthole. Must not grow. Must not emit. |
| Three-plant planted area | 0.156249 m² | NASA-design-value packing (S8) | Not this note’s resize. Do not hide the plants outside it. |

Wheeler kept the test article upright and noted a horizontal chamber is “a more likely situation for space setting (e.g., on Mars)” (TM p. 7). Copying 3.7 m × 4.3 m as a settled Mars module remains an architectural gap (A1, S8). This hall does not have to become that cylinder to be honest.

### 2.3 Lighting split (presentation, not a kernel lamp model)

| System | Reads as | Must not read as |
| --- | --- | --- |
| Ceiling strips + dim cool fill | Cabin work light; a person can walk | Photoperiod, sunlight, crop PAR |
| Pink LED bar over the tray | Canopy; space-preferred hardware | Room architecture, a window, a sun |
| Porthole pane | Mars outside | Key light, greenhouse glazing, a leak |

Kernel does not model lamp type (S8 A1). Changing strip energy or canopy tint is art. Changing RUE is not.

---

## 3. What a later artist must still not invent

No NASA meter in this library for: porthole diameter, ISH interior layout, lamp-to-tray gap (S8 already flagged), BPC shelf-tank volume, hatch swing, or wall thickness of a flight pressure vessel. Primitives that *read* as vessel, deck, porthole, and two light systems are enough. Guessing those missing metres and calling them NASA is the same class of error as filling 64 trays.

Do not add reduced-pressure greenhouse science, 96% CO2 crop air, hypobaric lettuce, low-g physiology, or a sol clock in order to “feel more Martian.” S3 already called that a different, lethal scenario. The unfinished executive sentence is not a warrant to invent it.

---

## 4. What this note is not

- Not a new growth equation, RUE, footprint, or 2.35 g m⁻² day⁻¹ edit.
- Not a withdrawal of D-014 (tomato stays closed) or a reopening of D-015 (pressurized light-controlled cabin, viewport may show Mars, plants inside, stand-in shapes, tended series).
- Not a BPC-cylinder CAD set, not an ISH layout, not Phase C, not an exterior establishing shot.
- Not a replacement of S8 bench meters.
- Tests were not run; `sim/` and `game/` were not edited.
