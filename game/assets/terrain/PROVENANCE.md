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

## 2. Sculpted Martian Ventifact Basalt Rock & Cobble-Cluster Meshes (`game/assets/terrain/rocks/mars_basalt_rocks.glb`)

- **Generator Script:** `tools/blender/build_mars_geology_assets.py` (Blender 5.3.1 headless, original repo code, CC0 / MIT-compatible)
- **Baking Pipeline:** Each rock is sculpted as a **`~20,480`-triangle** hi-poly geological mesh (planar cleavage fractures, dreikanter wind-abraded keels, stepped strata, volcanic gas-vesicle pits, Voronoi fracture cracks) textured with CC0 `basalt_rock_*` (`dark_rock_02`) + subtle top-facet ferric dust, then decimated to **`~230–265` triangles**, Smart-UV unwrapped, and **Cycles hi-to-lo supersampled-baked (`1024² → 512²`)** for Tangent-Space Normal (OpenGL), Ambient Occlusion + Roughness (`ORM`), and BaseColor.
- **Coordinate & Grounding Contract (Godot Y-up):** All 6 meshes sit at origin `(0, 0, 0)` with ground contact at `y = 0.0` and a tapered buried root extending to `y ≈ -0.30 m` (or `-0.09 m` for cobble cluster) so zero rocks ever float on sloped terrain.

| Mesh Name in `mars_basalt_rocks.glb` | Target Role | Geological Archetype |
| :--- | :--- | :--- |
| **`Rock_Angular_01`** | Mid/large boulder | Sharp 13-plane fractured angular basalt boulder (`~1.0 m` unit radius) |
| **`Rock_Angular_02`** | Mid/large boulder | Elongated blocky columnar-basalt block with stepped cleavage shelf |
| **`Rock_Ventifact_03`** | Hero Mars boulder | Wind-fluted dreikanter faceted desert rock (Pathfinder / Spirit class) |
| **`Rock_Slab_04`** | Outcrop / crater rim | Low, wide stratified sedimentary/basalt outcrop slab with bedding benches |
| **`Rock_Pitted_05`** | Weathered volcanic boulder | Sub-angular vesicular basalt boulder with 64 carved volcanic gas pits |
| **`Rock_CobbleCluster_06`** | Near-boot dense scatter | Single batched 7-stone cluster (`~1.3 m` patch) of angular fist-to-boot cobbles |
