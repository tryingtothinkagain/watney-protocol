# Watney-Protocol research library

Local, open-access reference collection for the Martian agricultural simulator. The game brief (`MARTIAN_AGRICULTURE_GAME_AGENT_BRIEF.md`) requires a scientifically defensible model with conservation of mass and provenance on every parameter. This folder is the first-pass **systems-engineering and planetary foundation** library. Crop-physiology papers (lettuce, tomato, wheat cultivars, etc.) are a later phase.

**Collected:** 2026-10-30 (Pioneer Labs DMM and Ho 2022 xESM added same day)  
**Holdings:** 45 PDFs (plus notes)  
**Catalog:** [`CATALOG.md`](CATALOG.md)  
**Brief index:** `MARTIAN_AGRICULTURE_GAME_AGENT_BRIEF.md` §19  

If you add, remove, or move any document here, update §19 of the game brief **and** [`CATALOG.md`](CATALOG.md) in the same change.

## How to use this library

1. Start with [`00-notes/`](00-notes/) for extracted, sourced numbers you can put into the sim.
2. Open the PDF cited in the note before promoting a number into code.
3. Tag every sim parameter with its source (filename + table/page) and a confidence flag: `measured`, `NASA-design-value`, `extension-practice`, `vendor-claim`, or `gap`.
4. Prefer NASA technical reports and peer-reviewed papers over greenhouse-extension pamphlets. Extension sources are useful for failure modes and operating practice; they are not Mars-rated MTBF.

## Folder layout

| Folder | Contents |
| --- | --- |
| [`00-notes/`](00-notes/) | Working notes with extracted tables, units, caveats |
| [`01-hydroponics-systems-engineering/`](01-hydroponics-systems-engineering/) | NASA BPC/NFT crop-chamber hardware, nutrient delivery, CEA handbooks |
| [`02-life-support-esm-reliability/`](02-life-support-esm-reliability/) | Equivalent System Mass (ESM), BVAD, spares, reliability |
| [`03-nasa-colonization-architecture/`](03-nasa-colonization-architecture/) | DRA 5.0, SP-6107, Moon-to-Mars ADD, MEPAG goals, surface power |
| [`04-mars-regolith-simulants-chemistry/`](04-mars-regolith-simulants-chemistry/) | MGS-1, JSC Mars-1, MMS, Phoenix perchlorate |
| [`05-mars-geology-surveys/`](05-mars-geology-surveys/) | USGS SIM 3292 global geologic map, mineralogy, shallow ice |

Helpers: `_download.ps1` (URL list used for this haul), `_download-log.txt` (curl exit codes and sizes). Empty or HTML-error files from failed downloads were deleted.

## What this phase is for

The player starts with automated hydroponics. Before modeling individual plants, the sim needs:

- Consumable rates: water, nutrient salts, acid, lamp/LED hours, probe replacements, tubing, filters.
- Hardware lifetimes and failure modes: pumps, troughs, sensors, lighting, reservoirs.
- Logistics: Equivalent System Mass, crew-time, resupply mass, spares that grow with target reliability.
- Planetary constraints: which regolith you might later try to use, perchlorate, ice, power, and NASA mission architectures that set the imported-mass problem.

## Provenance convention

When a number moves from a PDF into notes or code:

```
source: Wheeler_2020_NASA-TM-20205008832 Table 2
value:  2 L m^-2 d^-1 water (lettuce, typical)
class:  NASA-design-value   # BPC recirculating NFT, ½ Hoagland, EC 1.2, pH 5.8
```

Do not mix commercial HDPE “50-year UV trough” claims with NASA BPC plastic-tray data. They are different materials, environments, and evidence grades.

## Gaps (see CATALOG “WANTED”)

Peer-reviewed, Mars-specific MTBF for NFT troughs, magnetic-drive pumps, pH/EC/DO probes, and peristaltic tubing is thin. The library currently uses:

- NASA BVAD logistics and lamp life for plant-growth chambers
- NASA BPC operating data for water / nutrient / acid
- ISS ECLSS pump/sensor flight MTBF as a **cautionary analog**, not as hydroponics hardware life
- Extension literature for Earth greenhouse failure modes (pump-off dry-root, PE bags ~2 y)

Those gaps should stay visible in the sim (unknown reliability, infant mortality, common-cause failures) rather than being filled with invented numbers.
