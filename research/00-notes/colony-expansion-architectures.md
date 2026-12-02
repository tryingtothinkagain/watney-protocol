# Colony expansion architectures

**Date:** 2026-11-01
**Author:** S13 science consultant
**Status:** Architecture-bounds note only. No code, JSON, parameters, Godot, brief, catalog, or decision edits. Does not withdraw D-009, D-014, or D-017. Does not open tomato, wheat, a gene editor, a diet ledger, or a second growth formula. Does not retune RUE, `footprint_m2`, SLA, or the 2.35 g m⁻² d⁻¹ structural rate.
**Authority:** `docs/decisions/D-018-lived-in-lab.md`; `docs/decisions/D-017-food-volume-scale.md`; `docs/decisions/D-009-conservation-tolerances.md`; Workers box in `research/00-notes/food-volume-scale.md`; Wheeler 2020 NASA/TM-20205008832 as already recorded there; S3 cabin boundary in `research/00-notes/phase-a-conservation-review.md` §4; S8/S11 pressurized-element rules; `research/00-notes/mars-foundation-background.md` (perchlorate, hydroponics-first). Handmer 2019 essays are cited from the URLs below, not copied into this library.

This note bounds the executive picture in D-018. It does not redesign it. The colony starts small, every space has a job, and it is operated like a laboratory. Later the player may build any of four feeding architectures. Those paths are **not balanced**. Classes below are **NASA-design-value**, **measured-system**, **engineer’s published argument** (Handmer), **approximation**, or **gap**. Handmer is never NASA-design-value.

---

## 1. Handmer — rigid dome vs tensile membrane

**Class: engineer’s published argument. Not NASA-design-value. Not the diet law.**

Source: Casey Handmer, “Domes are over-rated,” 2019-11-28, `https://caseyhandmer.wordpress.com/2019/11/28/domes-are-very-over-rated/`.

### Why a rigid pressurized dome fails on Mars (his claims)

On Earth a geodesic dome is a compressive shell. On Mars the same rigid pressurized dome is a tension structure that tries to pull out of the ground:

> While rigid geodesic domes on Earth are compressive structures, on Mars, a pressurized dome actually supports its own weight and then some. As a result, the structure is under tension and the dome is attempting to tear itself out of the ground. Since lifting force scales with area, while anchoring force scales with circumference, domes on Mars can’t be much wider than about 150 feet, and even then would require extensive foundation engineering.

He also argues the form does not grow: compound curvature, sealing at triangular junctions, no extension once occupied, and a need for tunnels because domes do not tessellate.

> Once a dome is built and the interior occupied, it can’t be extended. Allocation of space within the dome is zero sum…

> High tolerances, excessive weight, finicky foundations which are a single point of failure, major excavation, poor scaling, limited interior space, limited local production capability.

Those sentences are his engineering argument. This project does not adopt 150 ft as a NASA width limit, and it does not treat a geodesic dome as the late-game answer (D-018).

### What he proposes instead

A thin tensile membrane, pressure-stabilized, transparent, anchored by cables, extensible by adding area rather than by adding more domes:

> In contrast, a thin, flexible tensile membrane supported by its own pressure seems to be a step in the right direction.

> A multilayer ETFE fabric incorporating Kevlar fibers is an ideal material for both high performance yacht sails and transparent pressurized structures on Mars.

> To transmit pressure load into the ground, a pressurized ETFE membrane must be periodically anchored to the ground by steel cables that can be arbitrarily long, supporting ceilings high enough to permit cloud formation! Unlike a dome foundation, cable anchors can be pile driven from the surface with generic hardware and without trench excavation.

Closing image:

> Think instead of a gently puckered transparent plastic sky that stretches over the horizon in all directions, supported by a sparse forest of steel cables with endless open space between. A new savanna.

That is the “light, tensile, extensible, open, not a dome, transparent” surface D-018 names. The 2019-10-29 Starship essay already framed the same surface as tented, not canned:

> Mars city building is about tenting and pressurizing 10,000 sqft of the Martian surface, per person.

Source: Casey Handmer, “The SpaceX Starship is a very big deal,” 2019-10-29, `https://caseyhandmer.wordpress.com/2019/10/29/the-spacex-starship-is-a-very-big-deal/`.

**Allowed claim:** a broad tensile membrane on cables is one published way to hold a large pressurized surface area. **Not adopted from the same essays:** his 40 kPa cabin, his “spray warm water” perchlorate neutralization, his radiation argument, or his 10,000 sqft/person as a diet or habitat law. Perchlorate and raw regolith stay out of the kernel (`mars-foundation-background.md`; Hecht 2009 in this library). Plants still require a pressurized, controlled volume (S3 §4; Wheeler 2020: crop production for life support runs in protected, controlled environments).

### Scaling example (5000 → 10000 people)

From the 2019-11-28 essay, not a NASA table:

> What is the *per capita* pressurized area requirement on Mars? In a future post I’ll estimate this more rigorously but I believe it’s on the order of 10,000 sqft. If a Mars base is doubling its population every launch window, then the 5000->10000 person increment requires the addition of about a thousand acres of enclosed area, in just two years. This is about 3000 standard prefabricated domes (roughly one per person!), or less than two square miles of additional membrane, with distributed concurrent anchor construction. Only one of these methods scales easily!

His arithmetic check (his numbers, not this game’s): 5000 people × 10,000 sqft = 5.00 × 10⁷ sqft; 1 acre = 43 560 sqft; 5.00 × 10⁷ / 43 560 ≈ 1 150 acres, which is his “about a thousand acres.” Prefabricated domes vs membrane is his scaling contrast. Do not adopt the thousand-acre step as the game’s diet law.

---

## 2. Order-of-magnitude check against Wheeler ~50 m²

The diet law remains Wheeler ~**50 m² of crop per person for 2500 kcal** at ~40 mol m⁻² d⁻¹ PAR (NASA-design-value; Wheeler 2020 TM PDF pp. 5 and 11; D-017; food-volume-scale Workers box). Oxygen area ~20–25 m² is not food area. This note does not replace that law with Handmer’s acres.

Compare **only** as an order-of-magnitude check, 5000 people:

```
Wheeler calorie canopy:  5000 × 50 m² = 250 000 m²
Handmer thousand-acre step: 1000 acre × 4047 m² acre⁻¹ ≈ 4.05 × 10⁶ m²
4.05 × 10⁶ / 2.50 × 10⁵ ≈ 16
```

Handmer’s own per-person figure, converted, is the same mismatch:

```
10 000 sqft × 0.0929 m² ft⁻² ≈ 929 m² person⁻¹
929 / 50 ≈ 19
```

They disagree. They are also not the same quantity. Wheeler is **crop canopy for a calorie diet**. Handmer is **enclosed city area** (houses, schools, factories, farms, forests under one sky). This note does not “fix” either number. Rooms that feed people still size from the food-volume table. Handmer’s membrane is one way to *hold* a large pressurized area later; it is not a second diet.

---

## 3. ISS as an operating model, not a Mars hull

D-018: the early colony is operated like the ISS — a laboratory, packed so volume is not spare, each rack a system or an experiment. That is an **operating** claim. It is not a licence to copy the ISS truss, solar arrays, or orbital module stack as a Martian hull.

**Sourced operating point.** NASA, Destiny Laboratory Module page, `https://www.nasa.gov/international-space-station/destiny-laboratory-module/`:

> Destiny provides internal interfaces to accommodate 24 equipment racks for accommodation and control of ISS systems and scientific research.

NASA lists **24 racks: 13 scientific, 11 system**. Length **28 feet**, diameter **14 feet**, mass 32,000 pounds. Racks are assigned functions. That is the ISS idea this game may use: cramped, dedicated volume, one job per space.

**Metres (conversion of NASA feet, not a NASA SI drawing).** 28 ft × 0.3048 = **8.5 m**. 14 ft × 0.3048 = **4.3 m**.

**Pressurized volume.** The Destiny module page does not list it. A NASA education STEM PDF (`https://www.nasa.gov/wp-content/uploads/2023/03/edu-stemonstration-area-and-volume-final-508a.pdf`) lists Destiny **pressurized volume: 3,700 ft³**. Conversion: 3700 × 0.02832 ≈ **105 m³**, which is the usual “on the order of 100 m³.” A NASA history caption for the same module says the lab “added 3,800 cubic feet of volume.” The two cubic-foot figures are not identical. Treat ~100 m³ as **conversion of NASA-published cubic feet**, not as a flight CAD spec and not as a Mars can to copy.

Early Mars habitat in this game is cramped and every room has one job. It is a walkable pressurized **element** (NASA 2024 Moon to Mars Initial Surface Habitat language already in EARLY_DIRECTION / S8 / S11), not Destiny bolted to a truss, and not the 3.7 m × 4.3 m BPC cylinder rebuilt as a city.

---

## 4. Four architectures

Paths are available and **not balanced**. A player may build more than one. None of them is the opening picture. None of them converts the current lettuce harvest into people fed (D-009).

### 4.1 Standard shipping-container grow systems

**Allowed claim.** Replication and logistics. A cramped lab whose work is designing a standard grow unit, then repeating it, is a logistics architecture (D-011: finite upmass, locked manifests, later specialized settlements). The biology inside the can is still the same pressurized hydroponic identity already in the library (Wheeler NFT: trays, pump and reservoir outside the growing volume, light-controlled cabin). Repeating a box does not create a new crop model.

**Must not claim yet.** That a shipping container is a sourced NASA farm, or that this library contains a container-farm design (it does not: **gap**). Do not invent ISO metres, packing density, or a yield bonus for “containerized.” Do not dress empty repeated cans as harvests the kernel did not grow (D-017; S8: do not fill 64 trays).

### 4.2 Gene work

**Allowed claim.** A high-tech lab whose work is changing plants may be foreshadowed as a room. The brief’s Phase E is seed lots, inheritance of the existing trait bundle, controlled trials, selection, and a strain that is better in some conditions and worse in others. The kernel already stores seeded `trait_multipliers` on cultivar means (D-006 / Phase A contract: `rue`, `sla`, `transpiration`). That is the genetics that exist.

**Must not claim yet.** A splicing model, a gene editor, genomic sequence, or a wheat line built only to exercise genetics (brief Phase E; ROADMAP H4; D-018). Crossing stays closed until a sourced breeding model exists. The room may exist. The science does not open early.

### 4.3 Dense hydroponics, including “down into the ground”

**Allowed claim.** Volume and stacking are real. Wheeler’s Biomass Production Chamber put **20 m² of crop on four 5 m² shelves** inside a **3.7 m diameter × 4.3 m high** cylinder (measured-system / NASA-design-value; TM PDF p. 7; food-volume packing **2.31 m³ of chamber per m² of crop**). Vertical and horizontal dense hydroponics are that packing idea, not a new biology. Walkable single-floor packing in the food-volume note is a labeled **approximation** (5.0 m³ m⁻²), not NASA.

**Must not claim yet.** A sourced buried-farm design. Burial is a pressure-vessel, thermal, and regolith question. This library has **no** published buried-farm, lava-tube farm, or safe-cover-depth design (**gap**). Do not invent a safe burial depth. Handmer is not support for going underground: he argues tunnels are labor-intensive and that “the easiest level to build is at ground level” (2019-11-28). The executive still allows an underground hydroponic path; science has not sourced its hull. Plants in any buried volume would still be inside a pressurized, controlled cabin, not in unpressurized ground.

### 4.4 Wheat under a pressurized membrane

**Allowed claim.** A late, large pressurized acreage is one feeding path. Handmer’s tensile sky is one published way to hold that area (engineer’s published argument, §1). Wheat remains a **late crop** (brief §5.2 Stage 3; Phase F crop content; D-018: do not start the kernel there). The membrane is a pressure boundary. It is not open Mars.

**Must not claim yet.** A wheat growth model, a geodesic dome as the default, Handmer’s thousand acres as the diet law, plants grown in unpressurized Mars air (~0.6 kPa, CO2-dominated, S3 §4), or raw-regolith / perchlorate farming in the kernel. Hydroponics-first stands. Perchlorate stays a toxin in this library (Hecht 2009; `mars-foundation-background.md`). Do not adopt Handmer’s warm-water spray as neutralization.

---

## 5. Starvation, and what this note does not build

D-018: if people become reliant on the player’s food and that food fails, they can starve. That is a later consequence, not a difficulty slider, and it is **not** in the lettuce kernel.

D-009 forbids the conversion this pass would be tempted to fake:

> a harvest is not oven-dry weight, fresh-head weight, dietary protein, fertilizer-salt mass, or cabin oxygen yield of real lettuce.

The current lettuce harvest **cannot** be converted into deaths or into people fed. Structural kilograms, the 2.35 g m⁻² d⁻¹ rate, and the 24 m² salad drawing figure are not a diet ledger.

A future dependence model needs a diet ledger **this note does not build**. Name the stocks as **gaps**, not as invented numbers:

| Stock | Why a later ledger needs it | This note |
| --- | --- | --- |
| People | Headcount that can come to depend on local food | **gap** — no population figure |
| Days of food | Stored edible supply in dietary units, not structural kg | **gap** — no ration, no kcal from lettuce |
| Share of diet that is local | Fraction of that diet the player actually supplies | **gap** — no sourced salad percent; 1 m² person⁻¹ is S12’s drawing figure, not a NASA ration |

Do not fill those gaps here. Do not read Wheeler’s 50 m² as “this bench feeds N people.” Do not read Handmer’s 10,000 sqft as calories.

---

## Builders

The first habitat is a few cramped pressurized rooms, one job each. The bio lab is where the bench is. The player walks all of it. The farm is one job, not the building.

It is not a dome city, not a 24 m² salad can pretending to be the colony, not open regolith fields, and not a gene editor.

ISS is how the rooms are run (assigned functions, packed volume), not a truss to copy.

Later paths may exist: repeating grow-containers, Phase E gene work, stacked hydroponics (burial still a gap), wheat under a tensile membrane. They are not balanced. None of them is the opening picture.
