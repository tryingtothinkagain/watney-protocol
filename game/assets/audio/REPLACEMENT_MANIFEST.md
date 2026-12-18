# Watney Protocol — 1:1 Audio Drop-In Replacement Manifest

> **How to Swap Any Sound (Zero Code Changes!):**
> Overwrite any `.wav` file in `game/assets/audio/` using the **exact filename** below, keep **44.1 kHz (or 48 kHz) 16-bit PCM `.wav`**, and restart the game. `WatneyAudioManager` loads every clip directly from disk (`AudioStreamWAV.load_from_file`) and auto-configures loop points for all `amb_*.wav` files — no re-import or GDScript edits needed!
>
> **Regenerate Procedural Baselines Anytime:**
> ```powershell
> py -3 tools/audio/generate_placeholder_sfx.py
> ```

---

## Top Home-Foley Drop-In Priority Legend
- **🔥 TOP SWAP (Real Mic / 5V Pump Crushes Synth!)** — Huge realism jump when replaced with Samuel's home recordings.
- **✅ GREAT AS-IS (Optional Upgrade)** — Procedural DSP already sounds authentic; swap only if you capture a favorite real-world take.

---

## 1:1 Drop-In Asset Table (`game/assets/audio/`)

| # | Exact Filename | Swap Priority | Channels | Target Format | Duration | Loop Points (Frames @ 44.1 kHz) | Peak Target | What It Plays For & Best DIY Recording Source |
|---|---|---|---|---|---|---|---|---|
| 1 | `amb_hab_eclss_hum.wav` | ✅ Great as-is | Stereo (2 ch) | 44.1 kHz / 16-bit PCM | `6.00 s` | `0 → 264,600` (seamless crossfade) | `-9.5 dBFS` | Pressurized H1/H2/H3/H4-H6 habitat ECLSS ventilation hum. *(Optional: quiet bathroom exhaust / HVAC vent recorded 50 cm away, heavy LPF < 1.2 kHz.)* |
| 2 | `amb_lab_hydro_hum.wav` | 🔥 **TOP SWAP** | Stereo (2 ch) | 44.1 kHz / 16-bit PCM | `5.00 s` | `0 → 220,500` (seamless crossfade) | `-9.5 dBFS` | H2 Executive Suite Agronomy Lab ambient bed. **Swap idea:** real aquarium air stone / drinking-straw micro-bubbles + submerged pump hum in a plastic bucket! |
| 3 | `amb_mars_wind_helmet.wav` | ✅ Great as-is *(or NASA PD)* | Stereo (2 ch) | 44.1 kHz / 16-bit PCM | `6.00 s` | `0 → 264,600` (seamless crossfade) | `-9.0 dBFS` | Exterior Mars `8.75 mbar` muffled wind + xEMU PLSS helmet circulation fan. *(Future: layer NASA Perseverance SuperCam Mars wind, 100% Public Domain!)* |
| 4 | `sfx_airlock_depress.wav` | ✅ Great as-is | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `2.20 s` | One-shot | `-6.0 dBFS` | EVA airlock depressurization (`101.3 → 0.6 kPa`). Matches `AirlockController` cycle timing. *(Optional: canned air / Instant Pot release swept downward.)* |
| 5 | `sfx_airlock_repress.wav` | ✅ Great as-is | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `2.20 s` | One-shot | `-6.0 dBFS` | EVA airlock repressurization (`0.6 → 101.3 kPa`) + equalization valve click. |
| 6 | `sfx_airlock_hatch_slide.wav` | 🔥 **TOP SWAP** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `1.10 s` | One-shot | `-6.0 dBFS` | Heavy titanium EVA airlock inner/outer hatch unlatch + slide. **Swap idea:** Instant Pot / heavy Dutch oven latch clank + heavy sliding door! |
| 7 | `sfx_door_slide.wav` | 🔥 **TOP SWAP** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.45 s` | One-shot | `-6.0 dBFS` | Interior hab proximity pocket-doors (`SlideDoor`, `0.35 s` travel). **Swap idea:** smooth closet/patio door or soft-close kitchen drawer glide! |
| 8 | `sfx_switch_click.wav` | 🔥 **TOP SWAP** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.09 s` | One-shot | `-6.0 dBFS` | Physical wall rocker light switches (`LightSwitch`). **Swap idea:** real household wall rocker switch clicked 10–15 cm from mic! |
| 9 | `sfx_peristaltic_dose.wav` | 🔥 **#1 TOP SWAP!** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.85 s` | One-shot | `-6.0 dBFS` | 4-Head Peristaltic Doser pulse (`Part A/B/pH-/pH+`). **Swap idea:** Samuel's **real 5V peristaltic pump** pumping water for ~0.8–1.0 s on a folded bath towel! |
| 10 | `sfx_harvest_snip.wav` | 🔥 **TOP SWAP** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.35 s` | One-shot | `-6.0 dBFS` | Crop harvesting (lettuce/tomato/potato). **Swap idea:** real romaine lettuce/celery leaf snap + kitchen scissors snip at 15 cm! |
| 11 | `sfx_footstep_tile.wav` | 🔥 **TOP SWAP** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.18 s` | One-shot | `-6.0 dBFS` | Indoor rubber-sole footsteps on basalt-concrete hab/lab deck (`WatneyAudioManager` adds `±5%` pitch randomization automatically!). |
| 12 | `sfx_footstep_regolith.wav` | 🔥 **TOP SWAP** | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.22 s` | One-shot | `-6.0 dBFS` | Exterior EVA boot steps on Martian regolith gravel. **Swap idea:** boot stepping on driveway gravel / coarse sand in a tray, low-passed < 2 kHz! |
| 13 | `sfx_ui_beep_ok.wav` | ✅ Great as-is | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.14 s` | One-shot | `-6.0 dBFS` | NASA telemetry confirm chirp (Lab PC, probe settle, SOP `[PASS]`, Build Mode confirm). |
| 14 | `sfx_ui_alert_warn.wav` | ✅ Great as-is | Mono (1 ch) | 44.1 kHz / 16-bit PCM | `0.42 s` | One-shot | `-6.0 dBFS` | Measured two-pulse caution alert (SPE solar storm, low O₂, pump dry-run seize, pH drift). |

---

## Quick Technical Rules for Drop-In Swaps
1. **Mono for `sfx_*.wav`, Stereo for `amb_*.wav`:** Godot's `AudioStreamPlayer3D` requires **mono** `.wav` files for accurate 3D directional panning.
2. **Seamless Loop Seams (`amb_*.wav`):** Crossfade the last `~0.5–0.8 s` into the start so `|sample[-1] - sample[0]| < 0.02` (zero pop on loop wrap). `WatneyAudioManager` automatically sets `LOOP_FORWARD` across the entire clip length for `amb_*` files, so any duration (e.g., `5–12 s`) works seamlessly!
3. **Headroom & Zero Clipping:** Keep `sfx_*.wav` peaks near **`-6 dBFS`** (`~0.50` linear) and `amb_*.wav` peaks near **`-9 dBFS`** (`~0.35` linear) so layered pumps, footsteps, and alerts never clip `Master`.
4. **Raw Foley Drop Folder:** If you'd rather drop raw unedited recordings into `raw_foley/`, we can denoise, trim, loop-crossfade, normalize, and export them into `game/assets/audio/` automatically.
