# NPC Character Assets Provenance & License (`game/assets/npc/`)

All 3D character meshes, morph targets, skeleton definitions, skinning weights, and source textures baked into `harlan_reeves.glb` (and subsequent crew rigs built via `tools/build_human_rig.py`) are **Creative Commons CC0 1.0 Universal (Public Domain)** with full commercial and redistribution rights and zero attribution legally required.

## Upstream Sources
1. **MakeHuman / MPFB2 Core Data** (`makehumancommunity/mpfb2`)
   - License: CC0 1.0 Universal (`LICENSE.ASSETS.md` in upstream repo; released to CC0 in September 2020 by Data Collection AB, Joel Palmius, Jonas Hauquier).
   - Used assets: `base.obj` (`hm08` anatomical human topology), `basemesh_vertex_groups.json`, `rig.game_engine.json` (53-bone humanoid rig), `weights.game_engine.json`, macrodetail male age/muscle/weight/ethnicity targets, facial structure morphs, and facial expression morph targets (`eye-left-closure`, `eye-right-closure`, `mouth-corner-puller`, `mouth-upward-retraction`, `eye-left-slit`, `eye-right-slit`).
2. **MakeHuman System Assets Pack** (`makehuman_system_assets_cc0.zip`)
   - Source: `https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip`
   - License: CC0 1.0 Universal
   - Used assets for **Dr. Harlan Reeves (`harlan_reeves.glb`)**:
     - Skins: `middleage_caucasian_male` + `old_caucasian_male` (blended 56/44, 2048² albedo with 3D-projected salt-and-pepper trimmed beard/stubble + 1024² pore/stubble micro-normal + anatomical ORM roughness).
     - Eyes: `eyes/high-poly` (1,060 tris smooth inner eyeballs) + `brownlight_eye.png` (enhanced warm hazel-amber iris & natural sclera).
     - Hair, Brows & Lashes: `hair/short01` (salt-and-pepper short cropped hair + normal/ORM), `eyebrows/eyebrow008` (salt-and-pepper), `eyelashes/eyelashes01`.
     - Attire: `clothes/male_casualsuit05` (lengthened open coat transformed into crisp matte off-white TIST lab coat over chambray-blue collared shirt and dark charcoal-slate chinos, 2048² albedo + 1024² fold/weave normal & matte ORM) and `clothes/shoes01` (weathered chestnut leather work shoes + charcoal socks).
3. **Original Project-Authored Assets (`tools/build_human_rig.py`, `game/scripts/npc/human_npc_rig.gd`)**
   - Procedurally fitted thin-frame professor spectacles (`Spectacles` mesh bound to `head`).
   - Chipped ceramic TIST coffee mug prop (`BoneAttachment3D` on `hand_l`).
   - Skeletal animations (`idle_standing`, `explain_gesture`, `nod_approve`, `walk`) authored with analytical arm IK, head/torso collision clearance, and exact skinned shoe-sole floor grounding (`y = 0.000 m`).

## Reproducibility
Cache upstream CC0 MakeHuman/MPFB2 archives under `%TEMP%\mh_cc0_work` (never committed to git) and run:
```powershell
py -3 tools/build_human_rig.py --preset harlan_reeves
```
