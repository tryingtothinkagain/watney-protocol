# Third-Party Notices

This repository contains the following third-party materials, which are **not** covered by Samuel Mayfield's copyright in [`LICENSE`](LICENSE) and remain subject to their respective licenses and copyright notices.

## Game Assets

### The Milky Way Panorama (Night Skybox)

- **Tracked files:**
  - `game/assets/sky/eso_milky_way_4k.jpg`
  - `game/assets/sky/ATTRIBUTION.txt`
- **Title:** *The Milky Way panorama*
- **Credit:** ESO / S. Brunier (European Southern Observatory)
- **Source:** https://commons.wikimedia.org/wiki/File:ESO_-_Milky_Way.jpg
- **Modifications:** Downscaled from the 6000×3000 original to a 4096×2048 equirectangular JPEG using Lanczos resampling for use as the Martian night skybox (`game/scripts/world/mars_clock.gd`, `game/shaders/mars_sky.gdshader`).
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/

## Scientific Reference Library (Non-Game Research PDFs)

The following folders contain 45 third-party reference PDFs tracked locally for scientific provenance during simulation design (not bundled into or distributed as game assets):

- `research/01-hydroponics-systems-engineering/` (14 PDFs)
- `research/02-life-support-esm-reliability/` (9 PDFs)
- `research/03-nasa-colonization-architecture/` (9 PDFs)
- `research/04-mars-regolith-simulants-chemistry/` (8 PDFs)
- `research/05-mars-geology-surveys/` (5 PDFs)

These publications include U.S. Government technical reports and survey maps (NASA, USGS), peer-reviewed open-access journal articles, bioRxiv preprints, university agricultural extension handbooks, an FAO handbook, and a simulant fact sheet. Complete bibliographic citations and download URLs for every tracked PDF are documented in [`research/CATALOG.md`](research/CATALOG.md). Each publication remains under its respective authors' or publishers' copyright, open-access license, or U.S. Government public-domain status.

*(Original project working notes in `research/00-notes/` and original project documentation remain covered by [`LICENSE`](LICENSE).)*
