# Martian Surface Terrain & Geology Assets — Provenance & Licensing

All assets under `game/assets/terrain/pbr/` and `game/assets/terrain/rocks/` are **100% CC0 1.0 Universal (Public Domain)** or **original repository-generated Blender 5.3.1 geometry**, strictly commercial-safe with zero attribution restrictions.

---

## 1. Real Scanned CC0 PBR Ground & Basalt Texture Sets (`game/assets/terrain/pbr/`)

Every material set provides three tightly packed, tileable textures (total directory footprint: **`~18.0 MB`**):
- **`*_albedo.jpg`** — `2048×2048` sRGB diffuse albedo (neutral natural sand/gravel/crust/basalt ready for Arcadia Planitia iron-oxide shader tinting)
- **`*_normal.png`** — `1024×1024` lossless 8-bit **OpenGL (`+X, +Y, +Z`)** tangent-space normal map (re-normalized after downsampling)
- **`*_rough_ao_height.png`** — `1024×1024` linear packed utility map:
  - **`R` = Roughness**
  - **`G` = Ambient Occlusion**
  - **`B` = Height / Displacement**

| Prefix | Martian Role | Source Provider | Asset ID | License | Source URL |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`sand_ripples_*`** | Fine wind-rippled aeolian sand & dust sheets | **ambientCG** (Lennart Demes) | **`Ground097`** | CC0 1.0 Public Domain | https://ambientcg.com/view?id=Ground097 |
| **`gravel_regolith_*`** | Coarse angular basaltic gravel & stony Perseverance-class apron regolith | **ambientCG** (Lennart Demes) | **`Gravel040`** | CC0 1.0 Public Domain | https://ambientcg.com/view?id=Gravel040 |
| **`silt_crust_*`** | Dry sun-baked polygonal cracked Martian silt/playa crust | **Poly Haven** | **`dry_ground_01`** | CC0 1.0 Public Domain | https://polyhaven.com/a/dry_ground_01 |
| **`basalt_rock_*`** | Dark fractured, stratified volcanic basalt cliff & boulder surface | **Poly Haven** | **`dark_rock_02`** | CC0 1.0 Public Domain | https://polyhaven.com/a/dark_rock_02 |

*(Note: Poly Haven source `arm` maps store `R=AO, G=Roughness, B=Metallic`; during packing these were remapped to our unified shader contract **`R=Roughness, G=AO, B=Height`** so all 4 sets share identical channel layout.)*

---

## 2. Hero-Quality Martian Ventifact Basalt Rock & `< 10 cm` Cobble-Cluster Meshes (`game/assets/terrain/rocks/mars_basalt_rocks.glb`)

- **Generator Script:** `tools/blender/build_mars_geology_assets.py` (Blender 5.3.1 headless, original repo code, CC0 / MIT-compatible)
- **Hero Baking Pipeline:** Each boulder is sculpted at **`81,920` triangles** hi-poly (`56,320` tris across the 11-stone cobble cluster) with real Poly Haven `dark_rock_02` scanned micro-displacement, sharp multi-plane geological cleavage fractures, conchoidal spalls, dreikanter wind-fluting, flaky sedimentary strata, 110 compound irregular lava gas vesicles, and domain-warped Voronoi fractures; decimated to **`1,260–1,620` triangles**; Smart-UV unwrapped; and **Cycles hi-to-lo baked at `2048×2048`** (`1024×1024` for the `< 10 cm` cobble cluster) into embedded lossless OpenGL Tangent-Space Normals, Ambient Occlusion + Pointiness Cavity + Roughness (`ORM`), and sRGB dusty basalt Albedo with trapped ferric pit silt & micro-chipped ridge wear.
- **Coordinate & Grounding Contract (Godot Y-up):** All 6 meshes sit at origin `(0, 0, 0)` with ground contact at `y = 0.0` and a tapered buried skirt extending to `y = -0.23..-0.29 m` (or `-0.02..-0.04 m` for the `< 10 cm` cobble cluster) so zero rocks ever float on steep crater rims.

| Mesh Name in `mars_basalt_rocks.glb` | Triangles | Baked Maps | Geological Archetype |
| :--- | :---: | :---: | :--- |
| **`Rock_Angular_01`** | `1,620` | `2048²` | Sharp 15-plane fractured angular basalt boulder w/ conchoidal spalls & chipped ridges |
| **`Rock_Angular_02`** | `1,620` | `2048²` | Blocky layered dark basalt w/ stepped cleavage ledges & wind-scoured basal undercut |
| **`Rock_Ventifact_03`** | `1,620` | `2048²` | Mars Pathfinder / Curiosity dreikanter wind-sculpted ventifact w/ directional flutes |
| **`Rock_Slab_04`** | `1,450` | `2048²` | Low wide stratified sedimentary/basalt outcrop slab w/ flaky horizontal bedding benches |
| **`Rock_Pitted_05`** | `1,620` | `2048²` | Deeply weathered vesicular volcanic basalt w/ 110 sculpted irregular lava gas cavities |
| **`Rock_CobbleCluster_06`** | `1,260` | `1024²` | Organic irregular Perseverance lag scatter of 11 sharp angular `< 10 cm` (`3.8–9.6 cm`) pebbles over a `~1.4 m` patch |
