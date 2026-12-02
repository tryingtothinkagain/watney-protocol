# Food volume scale

**Date:** 2026-11-01
**Author:** S12 science consultant
**Status:** Volume-scale note only. Required table for D-017. No code, JSON, parameters, Godot, brief, catalog, or decision edits. Does not withdraw D-009. Does not open tomato (D-014). Does not retune RUE, `footprint_m2`, SLA, or the 2.35 g m⁻² d⁻¹ structural rate. Does not convert that rate, or any harvest, into people fed.
**Authority:** `docs/decisions/D-017-food-volume-scale.md`; `docs/decisions/D-009-conservation-tolerances.md`; Wheeler 2020 NASA/TM-20205008832 in this library; `research/00-notes/hydroponics-consumables-and-component-life.md` §1.4; `research/CATALOG.md` Wheeler 2020 entry (read, not edited); `research/00-notes/mars-foundation-background.md`; `research/00-notes/phase-a-facility-architecture.md` (bench 0.156249 m²; hall 16 × 7 × 3.2 m).

Every worker sizes the agricultural built environment from this table. Rooms and copy do not invent a tighter people-fed count. Classes below are **NASA-design-value** (Wheeler life-support area or BPC packing), **measured-system** (published BPC cylinder, or the Godot hall as it stands), **approximation** (executive head-counts, packing that is not NASA, the salad drawing figure), or **gap**.

---

## 1. Two numbers, always together

D-017: growing area and pressurized volume, always paired.

1. **Growing area** — square metres of canopy that actually produce food.
2. **Pressurized volume** — the habitat that holds that canopy. Floor area of a walkable hall is not the crop area.

A harvest is not calories, protein, or people fed (D-009). Complete-diet area comes from the Wheeler ~50 m² / 2500 kcal line, not from the lettuce kernel. Lettuce structural mass stays the Phase A identity. This note does not read 2.35 g m⁻² d⁻¹ as a diet.

Crop order is unchanged and is not redesigned here: lettuce, dwarf tomato, other salad, potato only after cook/store, then staples. Staples are where a complete calorie diet becomes honest. Supplemental nutrition is the salad end of the same game.

---

## 2. Sourced anchors

### 2.1 Complete calorie diet — ~50 m² per person

Wheeler 2020, Abstract (PDF p. 5):

> Findings from these and related tests around the world suggest that with ~40 mol m⁻² day⁻¹ of PAR, about 20-25 m² of crops could supply the O₂ for one human, while about 50 m² would be required for food (dietary calories).

Wheeler 2020, “Requirements for human life support” (PDF p. 11):

> Based on the findings from the Russian Bios-3 project and NASA testing, about 20-25 m² of crops could supply the O₂ for one human, while about 50 m² would be required for dietary calories (2500 kcal person⁻¹ d⁻¹).

| Quantity | Value | Class | Source |
| --- | ---: | --- | --- |
| PAR for that area claim | ~40 mol m⁻² d⁻¹ | NASA-design-value | TM PDF p. 5 |
| Crop area for 2500 kcal, one person | **~50 m²** | NASA-design-value | TM PDF p. 11; catalog; hydroponics note §1.4; D-017 |
| Crop area for one person’s O₂ | **~20–25 m²** | NASA-design-value | TM PDF pp. 5 and 11 |
| Brief staple line | on the order of 40–50 m² per person for calories | same order; not a second law | brief §5.2 Stage 3 (not edited) |

**Oxygen area is not food area.** ~20–25 m² can keep one person in O₂. ~50 m² is the calorie diet. Workers do not mix those. A room that matches the oxygen number is not a complete menu.

Wheeler PDF p. 11 also says spices and flavours for a more complete diet would take more planted area than the 50 m² calorie figure. This table uses 50 m² as the calorie sizing anchor, not as a gourmet menu.

Lunar Palace 1 (Fu et al. 2016, cited on the same TM page): 69 m² supported 100% air and water and 55% food for three people. That is context, the same order as 50 m² per person for calories. It is not a second sizing law.

### 2.2 BPC chamber — 20 m² inside one cylinder

Wheeler 2020, Materials and Methods (PDF p. 7):

> The cylindrical chamber was 3.7 m diameter and 4.3 m high. … Internally, the chamber provided 20 m² of crop growing area separated on four vertically stacked shelves (5 m² each) … 16 trapezoidal shaped plastic trays (0.31 m² per tray), for a total of 64 trays.

| Quantity | Value | Class |
| --- | ---: | --- |
| Cylinder | 3.7 m diameter × 4.3 m high | measured-system (TM p. 7) |
| Crop area | 20 m² on four 5 m² shelves | NASA-design-value / measured chamber |
| Trays | 64 × 0.31 m² | NASA-design-value |
| Pump / reservoir | one pair per shelf, **outside** the chamber | NASA-design-value |

The kernel grows three lettuce on 0.156249 m². Do not dress 64 trays as if that kernel grew them (S8; D-017).

### 2.3 Fertilizer salt (context, not a new model)

BVAD 2022 citing Lunn et al. 2017, already in the consumables note: **90–100 kg fertilizer salt per crew-member per year** if plants supply all dietary calories. Repeat as logistics context for a full calorie diet. This note does not build a salt model, does not scale salt into a scene, and does not convert salt into people fed.

---

## 3. Two packings

Every scale rung below reports volume under both packings. A drawing states which packing it used.

### 3.1 BPC-like (stacked shelves in one cylinder)

Crop: **20 m²** inside a cylinder **3.7 m diameter × 4.3 m high**.

```
V = π × (3.7/2)² × 4.3
  = π × 1.85² × 4.3
  = π × 3.4225 × 4.3
  = 46.2 m³
```

**46.2 m³ / 20 m² = 2.31 m³ of chamber per m² of crop.**

| Quantity | Value | Class |
| --- | ---: | --- |
| Cylinder volume | **46.2 m³** | measured-system geometry (π on TM p. 7 meters) |
| Packing | **2.31 m³ m⁻²** | measured-system packing (46.2 / 20) |

This volume is the **crop chamber**. It is not crew quarters, not the nutrient tanks outside the chamber (TM p. 7: pump and reservoir outside), not power, not the two 40 kW fans or two 52 kW chillers (TM p. 8), and not structure beyond the cylinder. Wheeler’s ~400 m³ min⁻¹ of recirculated air at three to four exchanges per minute implies a larger HVAC loop than this geometric cylinder; that loop is not added into 46.2 m³.

### 3.2 Single-floor walkable (approximation, not NASA)

Assumption, in metres, labeled **approximation**:

- One planted layer. No stacked shelves.
- Planted strip **1.0 m** wide.
- Walk aisle **1.0 m** beside it (floor is twice the canopy).
- Clear headroom **2.5 m** (a person in the aisle, lamps over the tray).

**Volume per m² of crop = 2.0 m of floor × 2.5 m height = 5.0 m³ m⁻².**

This is not a NASA figure. It is looser than BPC-like packing (four shelves in 4.3 m) and much tighter than the current demonstration hall. If a drawing uses a different aisle or headroom, it states those metres and does not call them NASA.

---

## 4. Supplemental salad is a gap, then one drawing figure

Lettuce is not a complete diet. Supplemental nutrition is the salad end.

**Gap:** this library has no sourced supplemental lettuce area, no grams-per-person salad ration, and no NASA percent of diet from salad. Cornell’s 150 g head is a pond harvest target in the physiology note, not a daily ration. D-009 forbids converting a harvest into people fed. Do not invent a NASA percent.

Wheeler 2020 introduction (PDF p. 6) is qualitative, habitat-scale, not a per-person salad law:

> … smaller scale (< 5 m²) plant systems have been tested inside human habitats to simulate what might occur on early missions, where the plants might first be used to provide only supplemental fresh food (MacElroy et al., 1992; Massa et al., 2011).

**One labeled approximation the PM can reject. Not a sourced requirement.**

Take that < 5 m² ceiling against this note’s small-crew rung of 6 people:

```
5 m² / 6 people = 0.83 m² person⁻¹
```

Round to **1 m² of canopy per person** as the single salad drawing figure.

```
24 people × 1 m² = 24 m²
60 people × 1 m² = 60 m²
```

That arithmetic is S12’s, not Wheeler’s. It is one number so rooms can be sized. It is not a sourced salad requirement. If the PM rejects it, workers still may not invent a different salad law in a scene script; they wait for a replacement in this note. Do not read 1 m² / 50 m² as a NASA “2% of calories” claim. The 50 m² line is the calorie diet. The 1 m² line is only this drawing figure.

---

## 5. Required table

Executive scale rungs (dozens, millions, the integers 24, 60, 1 million) are **approximation** even when the per-person area is NASA-design-value. “Dozens” is not one integer; 24 and 60 are both approximation. Ten million is ×10, not a different law.

BPC-like volume = canopy × **2.31 m³ m⁻²**. Walkable volume = canopy × **5.0 m³ m⁻²**.

### 5.1 Current game (lettuce cell, not a diet)

| Piece | Value | Class |
| --- | ---: | --- |
| One bench | 0.156249 m² (3 × 0.052083) | NASA-design-value packing (S8; Wheeler 19.2 plants m⁻²) |
| Four benches | **4 × 0.156249 = 0.624996 m²** | NASA-design-value packing × four stands |
| Hall | 16 × 7 × 3.2 m = **358.4 m³** | measured-system (Godot stand-in); approximation as a NASA habitat |
| Crop | lettuce | Phase A kernel |
| Area ratio to 50 m² | **0.624996 / 50 = 0.0125 = 1/80** | area ratio only |

The benches are lettuce. The kernel harvest is not kcal. That 1/80 is an area ratio, not people fed. Under BPC-like packing the same 0.624996 m² would occupy about 1.4 m³ of crop chamber (0.624996 × 2.31). The 358.4 m³ hall is a walkable cell, not that packing. Empty pads are honest capital. Filling them with plants the kernel did not grow is not a harvest (D-017).

### 5.2 Complete calorie diet (50 m² rule)

Per-person **50 m²** is NASA-design-value. Head-count × 50 m² is approximation.

| Rung | People | Canopy (m²) | BPC-like volume (m³) | Walkable volume (m³) | BPC cylinders (20 m²) | Class of the rung |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| One person | 1 | 50 | 116 | 250 | 2.5 | NASA-design-value area; volumes from packings |
| Small crew | 6 | 300 | 693 | 1 500 | 15 | approximation (6 × 50) |
| Dozens, low | 24 | 1 200 | 2 772 | 6 000 | 60 | approximation (24 × 50) |
| Dozens, high | 60 | 3 000 | 6 930 | 15 000 | 150 | approximation (60 × 50) |
| One million | 1 000 000 | **5.00 × 10⁷** | **1.16 × 10⁸** | **2.50 × 10⁸** | 2.50 × 10⁶ | approximation (10⁶ × 50) |
| Ten million | 10 000 000 | 5.00 × 10⁸ | 1.16 × 10⁹ | 2.50 × 10⁹ | 2.50 × 10⁷ | ×10 of the million row; same law |

BPC-like volumes are canopy × 2.31 (50 × 2.31 = 115.5, shown as 116). Walkable volumes are canopy × 5.0.

50 million m² is 50 km² of canopy. That is a map-scale picture of one million people on the 50 m² rule, not a site plan.

Salt context only: 90–100 kg crew-member⁻¹ year⁻¹ on a full calorie diet (BVAD citing Lunn). At one million people that is 9.0 × 10⁷ to 1.0 × 10⁸ kg year⁻¹. Not a new model.

### 5.3 Supplemental salad (drawing figure, not a sourced requirement)

**1 m² canopy per person**, §4. PM may reject. Not NASA.

| Rung | People | Canopy (m²) | BPC-like volume (m³) | Walkable volume (m³) | BPC cylinders (20 m²) | Class |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Dozens, low | 24 | 24 | 55 | 120 | 1.2 | approximation; not a sourced requirement |
| Dozens, high | 60 | 60 | 139 | 300 | 3.0 | approximation; not a sourced requirement |

Salad for 24 people is about one BPC of canopy (20 m²), not 1 200 m². Using the 50 m² rule on the low end of the game is the wrong end.

---

## 6. What this note does not do

- Does not retune RUE, footprint, SLA, or 2.35 g m⁻² d⁻¹.
- Does not convert structural mass, fresh grams, or 2.35 g m⁻² d⁻¹ into people fed.
- Does not open tomato or write a tomato plan.
- Does not add a second growth formula.
- Does not claim that filling empty pads feeds anyone.
- Does not treat oxygen area as food area.
- Does not dress 64 BPC trays as the Phase A kernel.
- Does not invent a NASA percent of diet from lettuce, or a grams-per-person salad ration, except the one labeled drawing figure in §4.

---

## Workers

Draw canopy square metres and the pressurized room that holds them. Always both.

A complete calorie diet is 50 m² of crop per person at ~40 mol m⁻² d⁻¹. Oxygen area is 20–25 m²; that is not food.

The current hall is 0.62 m² of lettuce in 358 m³. That is 1/80 of one person’s calorie canopy. It is lettuce. The harvest is not kcal.

BPC-like packing: 20 m² of crop in a 3.7 m × 4.3 m cylinder, 2.31 m³ of chamber per m² of crop. That cylinder is the crop chamber, not quarters or tanks.

Walkable single-floor packing: 1 m aisle beside 1 m of canopy and 2.5 m headroom, 5.0 m³ per m² of crop. That packing is an approximation, not NASA.

Salad for dozens is not 50 m² each. The only salad number in this note is 1 m² per person, a drawing figure the PM can reject, not a sourced requirement.

Do not fill empty pads and call it a harvest. Do not dress 64 trays as this kernel. Do not convert 2.35 g m⁻² d⁻¹ into people fed.

One million people on a complete diet is 50 million m² of canopy. Ten million is ten times that, not a new law.
