# NPC Character Assets Provenance & License (`game/assets/npc/`)

All 3D character meshes, morph targets, skeleton definitions, skinning weights, and source textures baked into `harlan_reeves.glb` (and subsequent crew rigs built via `tools/blender/build_human_blender.py`) are **Creative Commons CC0 1.0 Universal (Public Domain)** with full commercial and redistribution rights and zero attribution legally required.

## Upstream CC0 Sources
1. **MakeHuman / MPFB2 Extension & Core Data** (`makehumancommunity/mpfb2`, `bl_ext.blender_org.mpfb`)
   - License: CC0 1.0 Universal (`LICENSE.ASSETS.md` in upstream repo; released to CC0 in September 2020 by Data Collection AB, Joel Palmius, Jonas Hauquier).
   - Used assets: `base.obj` (`hm08` anatomical human topology), `basemesh_vertex_groups.json`, `rig.game_engine.json` (53-bone humanoid rig), `weights.game_engine.json`, macrodetail male 59yo age/muscle/weight/ethnicity targets (`HARLAN_MACRO_DETAILS`), facial structure morphs, and facial expression morph targets (`eye-left-closure`, `eye-right-closure`, `mouth-corner-puller`, `mouth-upward-retraction`, `eye-left-slit`, `eye-right-slit`).
2. **MakeHuman System Assets Pack** (`makehuman_system_assets_cc0.zip`)
   - Source: `https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip`
   - License: CC0 1.0 Universal
   - Used assets for **Dr. Harlan Reeves v2 (`harlan_reeves.glb`, strictly clean-shaven)**:
     - Skins: `middleage_caucasian_male` + `old_caucasian_male` (blended 55/45, strictly clean-shaven 2048² weathered West Texas skin albedo + 1024² Cycles high-to-low wrinkle/pore normal + Cycles 48-spp AO / anatomical roughness ORM).
     - Eyes: `eyes/high-poly` (1,060 tris smooth inner eyeballs) + `brownlight_eye.png` (enhanced warm hazel-amber iris, gold collarette, upper-eyelid ambient shadow gradient).
     - Hair, Brows & Lashes: `hair/short01` base combined with swept-back salt-and-pepper strand cards (`Hair`), `eyebrows/eyebrow008` (salt-and-pepper), `eyelashes/eyelashes01` (with `eyes_closed` shape key).
3. **AmbientCG Photogrammetric PBR Materials** (`https://ambientcg.com/`)
   - License: CC0 1.0 Universal
   - Cached locally in `%TEMP%\wp_pbr_cache\` (excluded from git) and baked into `harlan_reeves.glb`:
     - **`Fabric036`** (`https://ambientcg.com/view?id=Fabric036`) — Fine matte plain cotton weave used for Harlan's rolled-sleeve washed sage-khaki utility shirt, heathered dark-charcoal crew-neck undershirt tee, olive NATO watch strap, and embroidered TIST chest patch.
     - **`Fabric030`** (`https://ambientcg.com/view?id=Fabric030`) — Solid heavy woven canvas used for Harlan's unzipped faded navy-slate field/utility vest.
     - **`Fabric066`** (`https://ambientcg.com/view?id=Fabric066`) — Fine tight utility twill/ripstop weave used for Harlan's dark slate-brown work chinos.
     - **`Leather026`** (`https://ambientcg.com/view?id=Leather026`) — Worn full-grain leather used for Harlan's scuffed chestnut waterproof lace-up work boots and dark-brown leather belt.
4. **Original Project-Authored Pipeline & Assets (`tools/blender/build_harlan_stage3.py`, `tools/blender/build_human_blender.py`, `game/scripts/npc/human_npc_rig.gd`)**
   - Headless **Blender 5.3.1 + MPFB2** procedural/tailored garment sculpting & **Cycles** ray-traced AO (`48 spp`) + High-to-Low sculpted tangent-space normal bakes (`Outfit_ShirtAndTee`, `Outfit_Vest`, `Outfit_Chinos`, `Outfit_Boots`).
   - Slim matte-gunmetal rectangular half-rim reading glasses (`Spectacles` + clear AR `SpectaclesLenses`).
   - Combined 1-draw-call `FieldAccessories` mesh: embroidered burnt-orange/maroon TIST chest pocket patch, stainless pocket dial thermometer, black Sharpie marker, laminated yellow-and-white pH/EC card, left-wrist brushed-steel analog field watch on olive NATO strap, and plain worn gold wedding band (`ring_01_l`).
   - Single-draw-call chipped cream-and-burnt-orange ceramic TIST coffee mug filled with glossy opaque strong black coffee (`BoneAttachment3D` on `hand_l` in `human_npc_rig.gd`).
   - Grounded skeletal animations (`idle_standing` right-leg contrapposto, `explain_gesture`, `nod_approve`, and `walk` unhurried `0.98 m/s` West Texas amble) with exact skinned boot-sole floor grounding (`y = 0.000 m`) and automatic optional Mixamo `.fbx` retargeting hook.

## Reproducibility
Cache upstream CC0 archives under `%TEMP%\mh_cc0_work` and `%TEMP%\wp_pbr_cache` (never committed to git) and run headless Blender 5.3.1:
```powershell
& "C:\Steam\steamapps\common\Blender\blender.exe" --background --python tools/blender/build_human_blender.py -- --preset harlan_reeves
```
This saves an inspectable `.blend` to `tools/blender/out/harlan_reeves.blend` (gitignored) and exports `game/assets/npc/harlan_reeves.glb`.
