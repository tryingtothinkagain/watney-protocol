# Phase A facility architecture (investor lettuce module)

**Date:** 2026-11-01
**Author:** S8 habitat science consultant
**Status:** Architecture note only. No code, JSON, parameters, Godot, brief, catalog, or decision edits. Does not reopen D-015. Does not withdraw D-014.
**Authority:** `docs/art/EARLY_DIRECTION.md` §2 and §5; `docs/decisions/D-015-investor-facility.md`; `docs/decisions/D-013-early-camera.md`; cabin boundary in `research/00-notes/phase-a-conservation-review.md` §4; bench scale in `research/00-notes/phase-a-nft-solution-chemistry.md` §4; BPC density in `research/00-notes/phase-a-lettuce-physiology.md`. Wheeler 2020 TM passages already quoted in those notes (PDF pp. 6–8, 12).

This note answers the two habitat-engineer questions left open in EARLY_DIRECTION §5, at the scale D-015 actually ships: a walkable pressurized lettuce cabin whose growth is the existing tended series. It does not invent a second growth formula and it does not retune `footprint_m2` or the 2.35 g m⁻² day⁻¹ structural rate.

Stand-in measured from `game/facility.gd` and `game/bed.gd` (read-only). Classes below are **measured** (Godot constants or Wheeler’s published chamber), **NASA-design-value** (BPC operating / packing number), or **approximation** (bench conversion the library does not publish as a NASA meter).

---

## 1. Answers

### 1.1 Dedicated growth cabin, pump outside the growing volume — not a crew-quarters rack

**Honest early salad farm:** a dedicated light-controlled growth volume with the circulating pump and reservoir **outside that growing volume**. That is the BPC architecture, not a rack sharing crew-quarters light and air.

Wheeler 2020 TM, Materials and Methods (PDF p. 7), already quoted in EARLY_DIRECTION §2 and the chemistry note §4:

> NASA’s Biomass Production Chamber (BPC) was a retired hypobaric test chamber… 3.7 m diameter and 4.3 m high… 20 m² of crop growing area separated on four vertically stacked shelves (5 m² each)… 16 trapezoidal shaped plastic trays (0.31 m² per tray), for a total of 64 trays… Each of the four growing shelves with 16 trays had one nutrient solution reservoir and one circulating pump located **outside of the chamber**, with the headspace of each tank vented back to the chamber.

Wheeler 2020 introduction (PDF p. 6), already the S3 cabin rule:

> Because of the harsh external environment of space, any crop production systems for life support would have to be carried out inside protected, controlled environments…

S3 conservation review §4: a pressurized Earth-normal cabin (setpoint T, setpoint RH, ideal-gas CO2 ppm) is the correct first boundary. Open Martian air is the wrong boundary. Physiology note Habitat section: these numbers are for a pressurized habitat bench, not open Martian air; there is no hypobaric, low-g, or 96% CO2 Mars-atmosphere physiology in the cultivar file.

**What the investor module is allowed to show (D-015, D-013 — not reopened):**

- A pressurized, light-controlled **dedicated crop cabin** the player walks. Plants stay inside. Shapes stay stand-ins. Growth is the tended lettuce series in `game/data/service_bay.json`.
- Pump and reservoir in a **service nook of the same module**, visible, outside the tray / canopy volume. D-013: “A separate service gallery is a later chamber problem.” That is the early-game translation of Wheeler’s “outside the chamber,” not a claim that this cabin *is* the 3.7 m × 4.3 m BPC.
- Not a rack in crew quarters. Not a 20 m² four-shelf chamber dressed as if the kernel ran 64 trays. Not a greenhouse open to Mars.

The player walking the cabin is BPC-like (operators opened the chamber doors). Sharing the crop volume with bunks, galley light, and uncontrolled daylight is not.

### 1.2 Viewport onto Mars is allowed; the growing volume does not share crop light with that window

**Viewport:** allowed. D-015 already decided a wall viewport may show Mars outside. D-013: a window is not required for the proof of concept; if a porthole is added, it is not the air the plants breathe. EARLY_DIRECTION option B: “Mars, if present at all, is a porthole, not the atmosphere the plants breathe.”

**Shared light:** no. The growing volume is an opaque, light-controlled cabin. Crop PAR is the LED canopy over the tray (Wheeler 2020 lighting section, PDF p. 12: LEDs preferred for space; BPC itself used 96 × 400 W HPS/MH, canopy-level PAR). The BPC was a closed hypobaric test chamber, not a greenhouse (EARLY_DIRECTION §5 Q2; Wheeler TM p. 7). A Mars-colored pane must not become the photoperiod, and habitat work lights must not wash the canopy as if they were the crop lamps.

The porthole is set dressing for “this can is on Mars.” It is not a solar greenhouse and not a leak to 0.6 kPa CO2-dominated air (S3 §4).

### 1.3 Bench dimensions a stand-in artist must match

Prefer the **model’s three-plant bench (~0.156 m²)** over dressing a 20 m² chamber. Three simulated plants must not be drawn as if each owns ~0.33 m².

| Piece | Artist must match | Class | Source |
| --- | --- | ---: | --- |
| Planted plan area, three plants | **0.156249 m²** (3 × 0.052083) | NASA-design-value | Physiology note: `footprint_m2` 0.052083 m² = 1/19.2; Wheeler 2020: six plants per 0.31 m² tray = 19.2 plants m⁻². Chemistry note §4: 3/19.2 = 0.156 m². Provenance: 1/19.2. |
| One BPC tray (context, not this bench) | 0.31 m² trapezoidal plastic, six lettuce | NASA-design-value / measured chamber | Wheeler TM p. 7; chemistry note §4 |
| Plant spacing, three heads in a row | **~0.23 m** center-to-center (span first-to-last **~0.46 m**) | NASA-design-value packing | Square pitch √(1/19.2) = 0.228 m. Do not use Cornell 38 plants m⁻² with BPC RUE (physiology caveat on `footprint_m2`). |
| Channel vs pond | Thin **NFT film channel** in a trapezoidal tray; almost no standing water. Sump holds the volume. | NASA-design-value architecture | Wheeler TM p. 7: recirculating NFT “minimized the amount of standing water volume and mass in the growing trays.” Chemistry note §4: channel hold-up order **1 L** for a short gutter; **10 L** is the opaque sump (`approximation`, band 5–20 L). Cornell pond recipe is comparison only, not this rig. |
| Lamp-to-tray gap | Close LED bar over **this** short tray, spanning the planted length. No published BPC lamp-to-tray meter in this library (PAR is reported at canopy). | approximation | Wheeler TM p. 8 and p. 12: lamps overhead, PAR at canopy; LEDs preferred for space. Do not copy the stand-in’s 0.70 m gap as NASA. |
| Pump and reservoir | **Beside** the tray in a service nook, still in frame; **not** under the plants, **not** a flooded tray. One pump + one reservoir per loop. Headspace conceptually vented to the cabin. | NASA-design-value location; 10 L sump is approximation | Wheeler TM p. 7: pump and reservoir outside the chamber, gravity return. D-013: service nook of the same module. Chemistry note §4: 10 L bench carboy for three plants. |
| Tray working height | ~0.85 m to tray top is a walkable bench height | approximation | Not a BPC number. BPC used four stacked 5 m² shelves inside a 4.3 m cylinder. Stacked-shelf aisle is a later camera (D-013). |
| Room envelope | Walkable pressurized can. Not 20 m² of crop. | approximation (demo cabin) | D-015 walk-through. BPC measured 3.7 m diameter × 4.3 m high, 20 m² crop (Wheeler TM p. 7). NASA 2024 Moon to Mars: Initial Surface Habitat is a pressurized habitable **element** (FN-H-101 L), not a dome (EARLY_DIRECTION §2). |

**Stand-in versus that table (measured from `game/bed.gd`):** tray 1.80 m × 0.55 m = **0.99 m²** at 0.85 m; LED bar at 1.55 m (gap **0.70 m**); three plants across **1.10 m** (0.55 m centers); channel 1.52 m × 0.20 m × 0.016 m on the tray; pump and 0.40 m-tall reservoir attached at x = 1.06 m, just past the tray end. Implied area per plant **0.33 m²**, **6.3×** the model cell. That is the drawing error this note exists to stop.

### 1.4 What the scene must not show

Same refuse list as EARLY_DIRECTION §2, plus D-014 and D-015:

- **Open air.** Not an open-air greenhouse. Not ambient Mars (~0.6 kPa, CO2-dominated, no stable liquid root-zone — S3 §4).
- **Regolith beds.** Not lettuce on bare regolith. D-015: plants are not grown in the open or in regolith. D-010: open-air lettuce on the Martian surface is not an early-game picture.
- **A dome city.** Habitat is a pressurized element, not a glass city (EARLY_DIRECTION §2, NASA 2024 Moon to Mars overview).
- **Tomato.** D-014 stands. No dwarf tomato, no DWC fruit rig, no six-plant Phase B scene.
- **A second growth formula.** D-015: the Godot scene does not invent one. Benches play the existing tended series. Do not retune RUE, footprint, or the 2.35 g m⁻² day⁻¹ structural rate (S7: 11.000521248 g / 0.156249 m² / 30 d = 2.347 g m⁻² d⁻¹).
- **64 occupied trays.** BPC had 64 trays; this kernel grows three lettuce on 0.156 m². Filling 64 trays with plants we do not simulate is the option-C lie (EARLY_DIRECTION §2 refuse list). Empty pads are honest capital.

Also do not show: a spreadsheet with no equipment; photoreal Mars as the atmosphere the plants breathe; Cornell floating pond in place of NFT film.

---

## 2. Numbers

### 2.1 BPC chamber (context — do not dress the investor cabin as this)

| Quantity | Value | Class |
| --- | ---: | --- |
| Cylinder | 3.7 m diameter × 4.3 m high, kept upright | measured (Wheeler TM p. 7) |
| Horizontal chamber | “a more likely situation for space setting (e.g., on Mars)” | Wheeler note, not a Mars layout (EARLY_DIRECTION option C) |
| Crop area | 20 m² on four 5 m² shelves | NASA-design-value |
| Trays | 16 per shelf × 4 = 64 trapezoidal, 0.31 m² each | NASA-design-value |
| Pump / reservoir | one pair per 5 m² shelf, **outside the chamber**, gravity return, headspace vented back | NASA-design-value |
| Atmosphere | doors closed leakage 5–10% vol/day; CO2 1000 or 1200 ppm in the light; O2 near 21 kPa; RH 65–75% | NASA-design-value (S3 §4) |
| Lettuce packing | thinned to six per tray = **19.2 plants m⁻²** at 9 d; harvest 28 or 30 d; 16/8 at ~300 µmol m⁻² s⁻¹; 23 °C | NASA-design-value (physiology note; Wheeler TM p. 9) |
| Lighting hardware in BPC | 96 × 400 W HPS and/or MH | measured-system |
| Lighting for a space picture | LEDs preferred; operating life >50,000 h | NASA-design-value (TM p. 12); presentation choice, kernel does not model lamp type (A1) |

Wheeler kept the test article upright. Copying 3.7 m × 4.3 m as a settled Mars module is an architectural gap (A1). The investor cabin does not have to be that cylinder.

### 2.2 Model bench (what growth actually occupies)

| Quantity | Value | Class |
| --- | ---: | --- |
| Plants simulated | 3 lettuce | Phase A / D-015 |
| `footprint_m2` | 0.052083 m² | NASA-design-value |
| Three-plant area | **0.156249 m²** | NASA-design-value packing |
| Tank | 10 L, ~3.3 L plant⁻¹ | approximation (chemistry note §4; band 5–20 L) |
| Channel hold-up | order 1 L thin film | approximation (chemistry note §4) |
| Structural rate on that footprint | **2.35 g m⁻² day⁻¹** (2.347) | measured from the production bench (S7 / P2). **Do not retune.** |
| BPC dry band (context only) | 6–8 g m⁻² d⁻¹, typical 6.2 | NASA-design-value; S7 comparison stands; not a reason to redraw area |

### 2.3 Godot stand-in as measured

From `game/facility.gd`: room **16 m × 7 m**, ceiling **3.2 m**; four floor pads 2.0 m × 1.1 m; Mars-colored viewport 1.8 m × 0.95 m on the far wall; ceiling work-light strips plus a cool directional fill; plants spawned **inside** the cabin on the pads.

From `game/bed.gd`: tray **1.80 × 0.55 m = 0.99 m²** at 0.85 m; LED housing at 1.55 m (gap 0.70 m); plant span 1.10 m; channel 1.52 × 0.20 × 0.016 m; reservoir cylinder r = 0.11 m, h = 0.40 m and pump box at x = 1.06 m beside the tray.

| Mismatch | Stand-in | Required |
| --- | ---: | ---: |
| Plan area | 0.99 m² | 0.156 m² planted |
| Area per plant | 0.33 m² | 0.052 m² |
| Row span (3 plants) | 1.10 m | ~0.46 m |
| Lamp bar length | 1.80 m | ~ planted length, not a hall fixture |
| Cabin crop area if all four pads planted | 3.96 m² of tray (or 8.8 m² of pads) | 4 × 0.156 = **0.62 m²** planted |
| BPC 20 m² / 64 trays | not on screen as empty capital | do not fill |

The 16 m × 7 m walkable envelope is a demonstration hall, not a NASA ISH and not 20 m² of lettuce. It may stay walkable. It must not be filled.

### 2.4 NFT film, not a pond

Chemistry note §4 and Wheeler TM p. 7: recirculating nutrient **film**; standing water lives in the sump. K-State MF1169 (EARLY_DIRECTION; hydroponics note): pump-off on a thin film kills on a minutes-to-hours clock — that is why the pump is an object on camera (D-013). Cornell CEA lettuce is a **pond** (DWC) at 38 plants m⁻²; Phase A does not use that recipe or that spacing.

A 0.20 m-wide, 1.6 cm-deep dark strip on a 0.55 m table already reads wetter than a film. Do not deepen it. Do not widen the tray to make a reflecting pond.

---

## 3. What the Godot stand-in pass should change

This is art/layout direction for the existing filler geometry. It is not a kernel change, not a JSON change, and not a new scene formula. D-015: shapes stay stand-ins.

1. **Shrink the planted tray to the model cell.** Trapezoidal NFT tray whose plan area is ~0.156 m² (or a 0.31 m² BPC tray with only three of six cells occupied — then the empty cells must look empty, not like 0.31 m² owned by three heads). Prefer the short three-plant tray over a half-empty 20 m² rack.

2. **Place three plants at BPC pitch.** ~0.23 m centers, first-to-last ~0.46 m, on the channel centerline. Stop using 1.10 m span. Leaf length stays in meters from `PhenotypeView` (EARLY_DIRECTION option B).

3. **Keep a thin channel, not a pond.** Film gutter on a trapezoidal plastic tray. Reservoir is the 10 L-class sump beside it. Gravity return still in frame.

4. **Scale the LED bar to the short tray and sit it as a canopy, not a ceiling.** Crop light is this bar. Do not treat the 0.70 m gap as a NASA number. Habitat ceiling strips and the directional fill must not read as the photoperiod.

5. **Keep pump and reservoir in a service nook beside the bench, outside the planted volume.** Visible; not under the tray; not inside the channel. One pair per bench loop. A separate BPC-scale gallery is out of scope (D-013).

6. **Keep the viewport as a small porthole.** Mars outside, plants inside. Do not enlarge it into a greenhouse wall. Do not light the canopy from the pane. Opaque cabin elsewhere.

7. **Four pads remain click-to-plant capital, not a farm.** At most four three-plant benches of the same tended series (0.62 m² planted). Do not spawn extra occupied trays, tomato, or a second growth record. Empty pads are correct.

8. **Do not retune growth.** The 2.35 g m⁻² day⁻¹ figure, `footprint_m2` 0.052083, and the tended series stay as they are. A smaller tray that matches the footprint makes the existing mass readable; a 0.99 m² tray makes three small heads look like a failed 1 m² crop.

---

## 4. What this note is not

- Not a new growth equation, RUE, or footprint edit.
- Not a withdrawal of D-014 (tomato stays closed) or a reopening of D-015 (pressurized light-controlled cabin, viewport may show Mars, plants inside, stand-in shapes, tended series).
- Not a BPC-cylinder CAD set, not an ISH layout, and not Phase C.
- Tests were not run; `sim/` and `game/` were not edited.
