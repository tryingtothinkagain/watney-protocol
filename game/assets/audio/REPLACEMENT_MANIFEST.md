# Watney Protocol — 1:1 Audio Drop-In Replacement Manifest (NASA-STD-3001 Vol. 2)

> **Acoustic Philosophy — "Sources Produce Noise, Not Vague Locations":**
> - **Main Menu:** 100% silent (`-inf dB`, reserved for future orchestral score).
> - **Common Living, Lounge, Galley, Crew Berths, Brick Tunnels & Elena's `H3 N-01` NC-25 Suite:** Truly quiet — **zero** room-wide location drones!
> - **Every Continuous Loop:** Broadband-natural, non-tonal (zero oppressive `55/110/220` or `60/120/240 Hz` sine stacks!), normalized gently to **`-18.0 dBFS` peak**, and placed on its exact physical 3D machine with tight inverse-square falloff + O(1) 34 cm concrete-slab and `SlideDoor` occlusion!
>
> **How to Swap Any Sound (Zero Code Changes!):**
> Overwrite any `.wav` file in `game/assets/audio/` using the **exact filename** below (`44.1 kHz` or `48 kHz`, 16-bit PCM `.wav`) and restart. `WatneyAudioManager` loads every clip directly via `AudioStreamWAV.load_from_file()` and auto-sets `LOOP_FORWARD` across the clip length for all `loop_*` / `amb_*` files!
>
> **Regenerate Procedural Baselines Anytime:**
> ```powershell
> py -3 tools/audio/generate_placeholder_sfx.py
> ```

---

## Swap Priority Legend
- **🔥 TOP SWAP (Real Mic / 5V Pump Crushes Synth!)** — Biggest realism jump from Samuel's home foley.
- **✅ GREAT AS-IS (Optional Upgrade)** — Broadband DSP already sounds clean and non-fatiguing.

---

## A. Intimate EVA Helmet & Physical 3D Point-Source Loops (13 Clips · `-18.0 dBFS` Peak)

| # | Exact Filename | Swap Priority | Ch | Dur | Loop End @ 44.1 kHz | Physical Machine / Source & DIY Swap Idea |
|---|---|---|---:|---:|---:|---|
| 1 | `amb_xemu_plss_whisper.wav` | ✅ Great as-is | 2 (Stereo) | `6.00 s` | `264,600` | NASA xEMU helmet laminar visor-defog airflow whisper (plays ONLY when `suit_donned == true` & in-game). Zero wind roar, zero tonal whine. |
| 2 | `loop_cdra_airflow.wav` | ✅ Great as-is | 1 (Mono) | `4.00 s` | `176,400` | Local CDRA/AHU units (`H1 B-02`, `H2`/`H3` north basement), CHX Dehumidifier, NOC SCADA rack, Keiko BSC, Tessa hood. *(Optional: quiet HEPA air purifier at 40 cm.)* |
| 3 | `loop_pump_glycol.wav` | 🔥 **TOP SWAP** | 1 (Mono) | `3.50 s` | `154,350` | Under-stair glycol circulation pump & graywater sump lift (`H1`/`H2`/`H3`), H3 RF coldplate. **Swap idea:** small muffled fluid pump / 5V pump inside a dampened plastic housing! |
| 4 | `loop_eclss_core.wav` | ✅ Great as-is | 1 (Mono) | `4.50 s` | `198,450` | `H1 B-02` Central RO/UPA/OGA life-support core (sealed behind B-02 door). |
| 5 | `loop_hydro_sump.wav` | 🔥 **TOP SWAP** | 1 (Mono) | `4.00 s` | `176,400` | Active `H2` Player Lab NFT bench sumps (`pump_on && water_l > 0.25`; 100% silent when idle!). **Swap idea:** submerged aquarium pump + gentle water return trickle in a plastic tub! |
| 6 | `loop_hydro_dwc_bubbles.wav` | 🔥 **TOP SWAP** | 1 (Mono) | `4.00 s` | `176,400` | Active `H2` DWC buckets & Mini-DWC germination trays (`aerator_on`). **Swap idea:** aquarium air stone or gently blowing through a thin drinking straw into water! |
| 7 | `loop_fridge_hum.wav` | ✅ Great as-is | 1 (Mono) | `3.50 s` | `154,350` | Galley fridges (`1.8 m` max reach — silent at dining table!), Keiko `-80 °C` cryo freezer, Lukas `-30 °C` chest, Ollie Li-Ion vault & berth NVMe NAS. |
| 8 | `loop_cnc_shop.wav` | 🔥 **TOP SWAP** | 1 (Mono) | `4.50 s` | `198,450` | `H1` Machine Shop CNC, `H2` Kwame rock saw, `H3` Mei basalt crusher, `H1` Medbay centrifuge (NPC duty-cycle gated!). **Swap idea:** Dremel / rotary tool or shop-vac at low speed! |
| 9 | `loop_gym_treadmill.wav` | ✅ Great as-is | 1 (Mono) | `4.00 s` | `176,400` | `H1` Basement treadmill (active ONLY while an NPC is running on it!). |
| 10 | `loop_gym_bike.wav` | ✅ Great as-is | 1 (Mono) | `3.50 s` | `154,350` | `H1` Basement magnetic exercise bike (active ONLY while an NPC is cycling!). |
| 11 | `loop_shower_mist.wav` | 🔥 **TOP SWAP** | 1 (Mono) | `4.00 s` | `176,400` | `H1`–`H3` Hygiene pod water-rationed Mars mist showers (active ONLY while occupied!). **Swap idea:** bathroom shower recorded from outside cracked door! |
| 12 | `loop_kiln_thermal.wav` | ✅ Great as-is | 1 (Mono) | `4.00 s` | `176,400` | `H3` Mei `1,350 °C` basalt sintering kiln (daytime firing `07:30–19:00` LMST, silent at night). |
| 13 | `loop_galley_cook.wav` | 🔥 **TOP SWAP** | 1 (Mono) | `4.00 s` | `176,400` | Active galley stove/kettle/sink, vanity rinse, and autoclave heating/sterilizing hold. **Swap idea:** gentle simmering pot / electric kettle warm-up! |

---

## B. Interactive Mechanical, Lab Foley, Hygiene & Telemetry 1-Shots (14 Clips · Mono)

| # | Exact Filename | Swap Priority | Ch | Dur | Peak | Trigger & DIY Recording Source |
|---|---|---|---:|---:|---:|---|
| 14 | `sfx_airlock_depress.wav` | ✅ Great as-is | 1 | `2.20 s` | `-6.0 dBFS` | EVA airlock depressurization (`101.3 → 0.6 kPa`) & autoclave steam vent. |
| 15 | `sfx_airlock_repress.wav` | ✅ Great as-is | 1 | `2.20 s` | `-6.0 dBFS` | EVA airlock repressurization (`0.6 → 101.3 kPa`) + equalization valve click. |
| 16 | `sfx_airlock_hatch_slide.wav` | 🔥 **TOP SWAP** | 1 | `1.10 s` | `-6.0 dBFS` | Heavy titanium EVA airlock inner/outer hatch slide. **Swap idea:** Instant Pot/Dutch oven latch + heavy sliding door! |
| 17 | `sfx_door_slide.wav` | 🔥 **TOP SWAP** | 1 | `0.45 s` | `-6.0 dBFS` | Interior hab proximity pocket-doors (`SlideDoor`). **Swap idea:** smooth closet/patio door or soft-close drawer! |
| 18 | `sfx_switch_click.wav` | 🔥 **TOP SWAP** | 1 | `0.09 s` | `-6.0 dBFS` | Physical wall rocker light switches (`LightSwitch`). **Swap idea:** real wall rocker switch 12 cm from mic! |
| 19 | `sfx_peristaltic_dose.wav` | 🔥 **#1 TOP SWAP!** | 1 | `0.85 s` | `-6.0 dBFS` | 4-Head Peristaltic Doser pulse (`Part A/B/pH-/pH+`). **Swap idea:** Samuel's **real 5V peristaltic pump** pumping water ~0.85 s on a folded bath towel! |
| 20 | `sfx_harvest_snip.wav` | 🔥 **TOP SWAP** | 1 | `0.35 s` | `-6.0 dBFS` | Crop harvesting (lettuce/tomato/potato). **Swap idea:** crisp romaine/celery snap + kitchen scissors snip! |
| 21 | `sfx_footstep_tile.wav` | 🔥 **TOP SWAP** | 1 | `0.18 s` | `-6.0 dBFS` | Indoor rubber-sole footsteps on basalt-concrete hab/lab deck (`±2%` L/R alternation + `±2.5%` variance auto-applied!). |
| 22 | `sfx_footstep_regolith.wav` | 🔥 **TOP SWAP** | 1 | `0.22 s` | `-6.0 dBFS` | Exterior muffled EVA boot crunch on dry Martian gravel (`-11.5 dB` suit-conducted mix). **Swap idea:** boot on driveway gravel / coarse sand! |
| 23 | `sfx_ui_beep_ok.wav` | ✅ Great as-is | 1 | `0.14 s` | `-6.0 dBFS` | Clean NASA telemetry acknowledge chirp (Lab PC, probe lock, SOP `[PASS]`, Build Mode). |
| 24 | `sfx_ui_alert_warn.wav` | ✅ Great as-is | 1 | `0.42 s` | `-6.0 dBFS` | Measured two-pulse caution alert (SPE storm, low O₂, pump dry-run seize, pH drift). |
| 25 | `sfx_toilet_vac_flush.wav` | 🔥 **TOP SWAP** | 1 | `1.80 s` | `-6.0 dBFS` | ISS-style vacuum-assist toilet flush when an occupied hygiene stall finishes (also cues a 5 s under-stair graywater lift!). **Swap idea:** vacuum hose suction pulse + clap shut! |
| 26 | `sfx_faucet_wash.wav` | 🔥 **TOP SWAP** | 1 | `1.60 s` | `-6.0 dBFS` | Soft basin handwash rinse + tap shutoff. **Swap idea:** bathroom sink faucet turned gently on/off! |
| 27 | `sfx_visor_dust_tick.wav` | ✅ Great as-is | 1 | `0.08 s` | `-12.0 dBFS` | Faint dry electrostatic sand-grain tick on polycarbonate xEMU visor during `DUST_STORM` outdoors (`-28 dB`, every `1.2–3.5 s`). |

---

## Quick Technical Rules for Drop-In Swaps
1. **Mono (`1 ch`) for all `loop_*` & `sfx_*` files:** Mandatory for accurate Godot `AudioStreamPlayer3D` spatialization and attenuation! Only `amb_xemu_plss_whisper.wav` is stereo (`2 ch`).
2. **Headroom Targets:** Keep all `loop_*` / `amb_*` peaks around **`-18 dBFS`** (`~0.126` linear) and 1-shots around **`-6 dBFS`** (`~0.50` linear; dust tick `-12 dBFS`).
3. **Seamless Loop Seams:** Crossfade the tail into the start so `|sample[-1] - sample[0]| < 0.02` (`WatneyAudioManager` auto-configures `LOOP_FORWARD` from `0` to end-of-file on load!).
4. **Total Budget:** All 27 files currently total **5.99 MB** (budget `< 7.50 MB`).
