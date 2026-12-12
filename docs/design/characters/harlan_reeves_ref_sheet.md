# Stage 2 Technical Character Reference Sheet — Dr. Harlan Reeves

![Dr. Harlan Reeves Turnaround Reference Sheet](harlan_reeves_turnaround.jpg)

> **Pipeline Stage:** Stage 2 — Technical Reference & Wardrobe Spec (`docs/AGENT_GUIDE.md` Rule #13)  
> **Status:** Awaiting **Director Approval Gate #2** → Stage 3 handoff to **Astra 6.3 (`codex.exe`) + Blender 5.3.1 + MPFB2**  
> **Target Scene:** Earth Pre-Deployment Tutorial — TIST CEA Training Bay (`game/scenes/earth_tutorial.tscn`)  
> **Target Engine & Budget:** Godot 4.8 Forward+ Vulkan · 1440p / 144 Hz (`<= 45,000` active tris · `<= 14` draw calls)

### Director Gate #1 Hard Locks (Non-Negotiable for Stage 3)
1. **STRICTLY CLEAN-SHAVEN:** **NO beard, NO mustache, NO jaw/chin stubble** — zero facial-hair cards, zero beard geometry, zero painted jaw-shadow stubble on the skin albedo. Clean, weathered, smooth-shaved 59-year-old jawline and upper lip.
2. **STRONG BLACK COFFEE:** His chipped ceramic TIST mug is filled with **glossy, opaque strong black coffee** (deep black-brown surface meniscus `#120A06`, `roughness 0.06`, zero cream/tan foam).

---

## 1. Character Identity & Silhouette Summary

| Attribute | Specification |
|---|---|
| **Full Name & Role** | **Dr. Harlan Reeves** — Senior Professor of Controlled-Environment Agriculture, TIST (Earth Tutorial Mentor) |
| **Age / Sex / Origin** | 59, Male, American (30 years running arid West Texas commercial greenhouses & NASA Veggie/APH review panels) |
| **Height / Eye Height** | **`1.810 m`** (boot soles flush at `y = 0.000 m`) · Eye height **`~1.695 m`** |
| **Build & Silhouette** | Sturdy, practical field-engineer academic build — broad shoulders, strong forearms (rolled-up sleeves), slight lived-in athletic torso (not bodybuilder, not frail). Unmistakable layered silhouette: **unzipped navy-slate canvas utility vest** over a **rolled-sleeve sage-khaki utility shirt**, **dark ripstop chinos**, and **chunky chestnut leather lug-sole work boots**. |
| **Face & Hair** | Strictly **clean-shaven**, sun-weathered West Texas complexion with honest crow's-feet, gentle forehead expression furrows, warm nasolabial laugh lines, intelligent hazel-amber eyes behind **slim matte-gunmetal half-rim reading glasses**, and neatly cropped **salt-and-pepper hair** with natural receding temples and softly feathered hairline breakup. |
| **Signature Posture & Props** | Relaxed **right-leg contrapposto bias** (subtly favoring his old college rugby knee — weight anchored on left leg, right foot turned out `~12°` with softly unlocked knee). Left hand holds his **chipped cream-and-burnt-orange TIST mug** of strong black coffee low near waist/lower-rib level; right arm relaxed and free for warm professorial explaining gestures. |

---

## 2. Proportions & MPFB2 Macrodetail Recipe (`Blender 5.3.1` + `bl_ext.blender_org.mpfb`)

### 2.1 Live Blender 5.3.1 MPFB2 Environment Audit (Verified)
- **Installed Extension:** `bl_ext.blender_org.mpfb` (`Build info 20261010`) at `C:\Users\Samuel\AppData\Roaming\Blender Foundation\Blender\5.3\extensions\blender_org\mpfb`
- **Built-in Rigs Available (`mpfb/data/rigs/standard/`):** `rig.game_engine.json` + `weights.game_engine.json` (53 bones — **required for Godot contract**), plus `rig.mixamo.json`, `rig.cmu_mb.json`, `rig.default.json`.
- **CC0 System Assets Note (Important for Stage 3):** MPFB2's `user_data` (`LocationService.get_user_data()`) currently reports empty asset roots (`roots = []`), while the full 280 MB CC0 MakeHuman System Assets pack is already cached locally at `%TEMP%\mh_cc0_work\makehuman_system_assets_cc0.zip`. Stage 3 should either extract it once via MPFB2's built-in `AssetService.fix_and_extract_asset_pack_zip(zip_path, LocationService.get_user_data())` or read upstream CC0 textures/meshes directly from that cache.

### 2.2 Exact Verified MPFB2 Python API Entrypoints
```python
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService

HARLAN_MACRO_DETAILS = {
    "gender": 1.0,        # Male
    "age": 0.78,          # 59yo mature weathered face & build (0.5 = ~25yo, 1.0 = ~75yo)
    "muscle": 0.62,       # Practical hands-on field-engineer strength (strong forearms/shoulders)
    "weight": 0.56,       # Sturdy lived-in academic build (never gaunt, never obese)
    "proportions": 0.55,  # Grounded realistic adult proportions
    "height": 0.68,       # Normalized cleanly to exact 1.810 m with boot soles at y = 0.000 m
    "cupsize": 0.5,
    "firmness": 0.5,
    "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
}

basemesh = HumanService.create_human(
    mask_helpers=True,
    detailed_helpers=True,
    extra_vertex_groups=True,
    feet_on_ground=True,
    scale=0.1,
    macro_detail_dict=HARLAN_MACRO_DETAILS,
)
rig = HumanService.add_builtin_rig(basemesh, "game_engine", import_weights=True)
```

### 2.3 Fine Facial & Anatomical Morph Targets (`TargetService.load_target`)
Apply these subtle structural targets (baked cleanly before exporting shape keys) for an unmistakable, warm, clean-shaven 59-year-old face — zero plastic symmetry:
- **Head & Jaw (Clean-Shaven Structure):** `head/head-age-incr` (`0.22`), `head/head-rectangular` (`0.18`), `chin/chin-width-incr` (`0.16`), `chin/chin-prominent-incr` (`0.12`), `chin/chin-cleft-incr` (`0.08`)
- **Cheeks & Laugh Character:** `cheek/l-cheek-bones-incr` & `r-cheek-bones-incr` (`0.20`), `mouth/mouth-laugh-lines-in` (`0.32`), `mouth/mouth-angles-up` (`0.11`)
- **Eyes & Brows:** `eyes/l-eye-height1-decr` & `r-eye-height1-decr` (`0.10` — natural relaxed mature lids, never doll stare), `eyes/l-eye-bag-incr` & `r-eye-bag-incr` (`0.12`), `nose/nose-point-width-incr` (`0.10`)
- **Upper Frame:** `torso/measure-shoulder-dist-incr` (`0.14`)

### 2.4 Required Facial Shape Keys (Preserved Unbaked on Export)
| Mesh | Shape Key Name | MPFB2 Expression Target Recipe | Runtime Purpose (`human_npc_rig.gd`) |
|---|---|---|---|
| `Body` | `eyes_closed` | `eye-left-closure` (`1.0`) + `eye-right-closure` (`1.0`) | Randomized 140–180 ms natural blinking + occasional double-blink |
| `Body` | `smile_warm` | `mouth-corner-puller` (`0.50`) + `mouth-upward-retraction` (`0.20`) + `eye-left-slit` (`0.24`) + `eye-right-slit` (`0.24`) | Warm Duchenne smile on player approach (`< 3.8 m`), speaking, & `nod_approve` |
| `Eyelashes` | `eyes_closed` | Transferred via `.mhclo` barycentric weights from `Body` | Keeps lashes locked to upper lid during blinks |

---

## 3. Wardrobe, Color Palette & PBR Material Spec (100% CC0)

All fabric, leather, and metal micro-detail should pull from **AmbientCG (CC0)** or **Poly Haven (CC0)** tileable PBR sets blended with **Blender Cycles 2K ray-traced AO (`48 spp`) + High-to-Low Sculpted Fold Normals** so every garment reads sharply under the bright TIST Earth Training Bay lights (ACES tonemapping, 4 high-bay OmniLights + TexasSun).

### 3.1 Anatomical Materials (Head, Skin, Eyes, Hair)
| Element | Hex / Color Target | Roughness / Specular | Source & Blender 5.3.1 Construction Notes |
|---|---|---|---|
| **Skin (`Body` — STRICTLY CLEAN-SHAVEN)** | Warm sun-weathered base `#C4977B` · Cheeks/nose/ears warm flush `#BD846A` · Jaw/temples subtle cool `#B8937D` · Muted lips `#9E695E` | Anatomical ORM: `0.42` T-zone, `0.50` cheeks, `0.58` neck/forearms/hands, `0.32` lips · Godot `subsurf_scatter_skin_mode = true`, `strength = 0.24` | Blend CC0 `middleage_caucasian_male` (55%) + `old_caucasian_male` (45%). **ZERO stubble/beard tint anywhere on jaw or upper lip.** Cycles high-to-low sculpt normal: gentle forehead lines, crow's-feet, glabellar crease, nasolabial folds, fine pores, forearm vein/tendon contour. Cycles 48-spp AO baked with hair, brows, glasses, and shirt collar occluding! |
| **Eyes (`Eyes`)** | Warm hazel-amber iris `#685234` with gold collarette `#8C6F3F` + dark charcoal limbal ring `#221D18` + soft off-white sclera `#DDD8D0` | `roughness 0.03`, `clearcoat 0.92`, `clearcoat_roughness 0.025`, `metallic_specular 0.88` | CC0 `eyes/high-poly` inner eyeballs (`1,060` tris). Bake a **soft upper-eyelid ambient shadow gradient across top 30% of sclera & upper iris** to kill wide-eyed CG stare. |
| **Hair (`Hair` + `HairCards`)** | Salt-and-pepper: warm iron-charcoal `#3B3835` mixed ~38% soft silver `#A8A49E` (lighter silver at temples) | `roughness 0.44–0.64`, `metallic_specular 0.34`, `TRANSPARENCY_ALPHA_HASH`, `CULL_DISABLED` | Sculpted short-cropped base volume (natural mature receding temples, soft feathered forehead alpha) + layered swept-back 3D crown/hairline strand cards (zero side tufts, zero hard cap edge). |
| **Eyebrows & Lashes** | Salt-and-pepper brows `#484440` / `#9A9690`; subtle dark-ash lashes `#36322E` | `roughness 0.72` / `0.64`, smooth `TRANSPARENCY_ALPHA`, `DEPTH_DRAW_DISABLED` | CC0 `eyebrow008` + `eyelashes01` (with `eyes_closed` morph), cleanly snapped to brow/lid with zero floating gap. |

### 3.2 Layered Earth Field-Agronomy Wardrobe & Signature Props
| Garment / Prop | Color Palette (Hex) | Roughness / Metallic | AmbientCG / Poly Haven CC0 Target | Tailoring & Sculpt Details for Stage 3 |
|---|---|---|---|---|
| **1. Heavy Cotton Utility Shirt** | Washed sage-khaki `#848C78` (subtle crease shading `#656C5B`) | `roughness 0.84–0.92`, `metallic 0.0`, `specular 0.15` | AmbientCG `Fabric026` / `Fabric030` (heavy cotton twill/canvas weave) | **Sleeves neatly rolled to mid-forearm** (visible cuffed roll + exposed weathered forearms/wrists!). Top collar button undone showing crew tee; chest button placket; **burnt-orange/maroon TIST woven shoulder/chest patch** (`#B84A24` / `#5E1D1A`); left breast pocket holding a **metal-stem pocket dial thermometer**, **black Sharpie marker**, and **peeking laminated yellow-and-white pH/EC card** (`#E8C645` / `#F0EFEA`). |
| **2. Crew-Neck Undershirt Tee** | Heathered dark charcoal `#35383D` | `roughness 0.88–0.94`, `metallic 0.0` | AmbientCG `Fabric036` (cotton jersey knit) | Visible naturally inside the unbuttoned V of the sage-khaki shirt collar with ribbed crew neckline and soft collar contact AO. |
| **3. Canvas Field / Utility Vest** | Unzipped faded navy-slate `#2F3E4E` (seams `#222E3A`) | `roughness 0.86–0.94`, `metallic 0.0` (zippers `#5E6268`, `metallic 0.75`, `roughness 0.36`) | AmbientCG `Fabric051` / Poly Haven `denim_fabric` or `canvas_01` | **Unzipped open front** framing the sage-khaki shirt + pocket tools. Structured padded shoulder yoke, stand collar, dual lower zippered cargo pockets + chest zip pocket, solidified fabric edge thickness (`~3 mm`) so lapels/edges never read paper-thin. |
| **4. Ripstop Work Chinos** | Dark slate-brown `#3E3A36` | `roughness 0.86–0.93`, `metallic 0.0` | AmbientCG `Fabric048` / `Fabric022` (fine ripstop grid / heavy twill) | Practical straight-cut leg with sculpted knee-back & front-thigh drape folds and subtle cuff break over the boot collars. |
| **5. Leather Belt & Buckle** | Worn dark-brown leather `#3D281B` · Brushed brass buckle `#9B7F46` | Leather `0.56–0.72` · Brass `metallic 0.82`, `roughness 0.34` | AmbientCG `Leather026` + `Metal032` | Seated cleanly around waist under open vest, slight wear patina along edges. |
| **6. Waterproof Leather Work Boots** | Scuffed chestnut leather `#6A3D22` (scuffed toe `#7E4F31`) · Thick dark lug soles `#1E1D1C` | Leather `0.48–0.68` · Rubber sole `0.86–0.94` | AmbientCG `Leather034` + `Rubber004` | Lace-up ankle-high field work boots with metallic speed-hooks, stitched welt rim, distinct thick dark lug tread sole (`y = 0.000 m` strictly flat!). |
| **7. Half-Rim Reading Glasses** | Slim matte-gunmetal frame `#2C3034` · Clear AR lenses `#0F1F1F` (`alpha 0.04`) | Frame `metallic 0.65`, `roughness 0.26` · Lens `roughness 0.02`, `clearcoat 1.0` | Procedural metal + optical glass | Slim rectangular half-rim frames + silicone nose pads resting cleanly on nose bridge, clearing brows cleanly (`~26 mm` ahead of eyeball center). Zero milky haze over hazel eyes! |
| **8. Field Watch & Wedding Band** | Brushed steel case `#969BA0` · White/dark dial · Olive nylon NATO strap `#4B543E` · Plain worn gold band `#C29B48` | Steel `metallic 0.85`, `roughness 0.28` · Nylon `0.86` · Gold `metallic 0.90`, `roughness 0.30` | AmbientCG `Metal012` + `Fabric026` | Analog field watch on **left wrist** (clearly visible below rolled sleeve!) + plain worn gold wedding band on **left ring finger** (`ring_01_l` weighted cleanly!). |
| **9. Chipped TIST Coffee Mug (Black Coffee!)** | Cream ceramic `#EAE6DC` · Burnt-orange TIST band `#B84A24` · Exposed stoneware rim chip `#746B61` · **Strong black coffee `#120A06`** | Ceramic `roughness 0.26` · Chip `0.88` · **Black coffee `roughness 0.06`, `specular 0.90`** | Procedural glazed ceramic (`BoneAttachment3D` on `hand_l` OR merged 1-draw-call prop) | Held naturally low in left hand (upright gravity-leveled, fingers wrapped around barrel/handle with thumb opposed). **Deep dark black-brown liquid surface (`#120A06`)** — zero cream! |

---

## 4. Animation, Rig & Godot 4.8 Integration Contract (Stage 3)

Stage 3's exported `game/assets/npc/harlan_reeves.glb` MUST drop directly into `game/scenes/npc/harlan_reeves_rig.tscn` and `game/scripts/npc/human_npc_rig.gd` with **zero breaking changes**:

### 4.1 Coordinate, Mesh & Performance Budget
- **Axes & Grounding:** Godot standard Y-up (`+Y`), facing local **`-Z`**, right **`+X`**. Lowest boot-sole vertex sits strictly at **`y = 0.000 m` (`±3 mm` max across every animation frame)**.
- **Total Height / Eye Height:** **`1.810 m`** / **`~1.695 m`** (update `harlan_reeves_rig.tscn` exports `character_height_m = 1.81`, `eye_height_m = 1.695` in Stage 3).
- **144 Hz / 1440p Budget:**
  - **Active Triangles:** **`<= 45,000` tris** (sweet spot `28,000–38,000` tris; cull hidden torso/upper-leg body faces covered by shirt/vest/chinos while keeping generous collar & mid-forearm rolled-sleeve margins!).
  - **Draw Calls:** **`<= 14` draw calls** (keep small props — pocket thermometer, Sharpie, pH card, buttons, watch, ring, TIST patch — merged into a single `LabAccessories` atlas mesh = 1 draw call; keep coffee mug 1 draw call).
  - **Cycles Bakes:** `2048×2048` Albedo JPEG + `1024×1024` Cycles High-to-Low Tangent Normal PNG + `1024×1024` ORM PNG (`R = Cycles 48-spp AO`, `G = Roughness`, `B = Metallic`).
  - **Editable Source:** Save `tools/blender/out/harlan_reeves.blend` (gitignored) so the Director can inspect materials/lighting/topology in Blender 5.3.1 anytime.

### 4.2 Mandatory 53-Bone `rig.game_engine` Skeleton Contract
`game/scripts/npc/human_npc_rig.gd` and `_HeadLookAtModifier` bind directly to these exact `rig.game_engine` bone names (identity rest rotations in glTF so post-animation look-at rotations compose cleanly!):
- **Spine & Gaze Chain (used by `_HeadLookAtModifier`):** `Root` → `pelvis` → `spine_01` → `spine_02` → `spine_03` (`18%` yaw / `12%` pitch) → `neck_01` (`34%` yaw / `34%` pitch) → `head` (`48%` yaw / `54%` pitch)
- **Arms & Prop Attachment:** `clavicle_{l,r}`, `upperarm_{l,r}`, `lowerarm_{l,r}`, `hand_l` (**`BoneAttachment3D` anchor for TIST coffee mug**), `hand_r`, plus all 30 finger bones (`{index,middle,ring,pinky,thumb}_{01,02,03}_{l,r}` — `ring_01_l` carries his gold wedding band!)
- **Legs & Grounding:** `thigh_{l,r}`, `calf_{l,r}`, `foot_{l,r}`, `ball_{l,r}`

### 4.3 Required Animation Set (`AnimationPlayer` Clips)
| Clip Name | Type / Duration | Choreography & Acting Spec |
|---|---|---|
| `idle_standing` | Loop (`~4.8 s`) | Asymmetric **right-leg contrapposto stance** subtly favoring his old rugby knee (weight settled on left leg, right foot turned out `~12°` with unlocked knee, relaxed right shoulder drop). Slow organic chest breathing, subtle weight micro-shift, left hand cradling the chipped TIST coffee mug low near waist/lower ribs, right hand relaxed at side with natural finger curl. |
| `explain_gesture` | Loop (`~3.8 s`) | Triggered when Harlan opens a briefing/dialogue modal (`set_speaking(true)`). Left hand keeps his coffee mug steady & level while his right hand lifts into warm, open-palm professorial teaching gestures with natural torso/shoulder follow-through (zero chest/face clipping). |
| `nod_approve` | One-shot (`~1.6 s`) | Triggered when the player completes a tutorial station (`trigger_nod_approve()`). Encouraging double-nod, slight proud posture lift, brief approving right-hand gesture, and `smile_warm` blendshape boost before blending smoothly back to `idle_standing`. |
| `walk` | Loop (`~1.16 s`) | Smooth, grounded natural adult stride (`~1.15 m/s`, `sole_y = 0.000 m`), contralateral shoulder/pelvis counter-rotation, natural arm swing (coffee mug hidden automatically during `walk`). |

### 4.4 Optional Free Mixamo `.fbx` Drop-Ins (For Ultra-Smooth Stage 3 Motion!)
If the Director wants real optical-mocap nuance on top of (or replacing) our procedural clips in Stage 3, drop these **4 free Mixamo `.fbx` files** (downloaded as **FBX Binary, 30 fps, "Without Skin"**, Uniform Keyframe Reduction `None`) into `C:\Users\Samuel\Documents\Mars\Blender Toys\` (right beside `X Bot.fbx`):
1. **`Breathing Idle`** *(or **`Standing Idle`** — search "Breathing Idle" on Mixamo)* → retargets cleanly to `idle_standing` (with left-arm coffee mug additive hold layered on top!).
2. **`Talking`** *(the relaxed single-hand professorial variant, or **`Standing Arguing` / `Explaining`** — Mixamo's calm `"Talking"` clip #1)* → retargets to `explain_gesture`.
3. **`Head Nod Yes`** *(or **`Happy`** short subtle nod)* → retargets to `nod_approve`.
4. **`Walking`** *(standard relaxed male `"Walking"` with **"In Place"** checked!)* → retargets to `walk`.

*(Note: MPFB2 ships `rig.mixamo.json` in `mpfb/data/rigs/standard/`, making Blender 5.3.1 Mixamo-to-`rig.game_engine` bone retargeting straightforward if those `.fbx` files are present — and if not present, Stage 3 falls back seamlessly to our audited contrapposto IK clips so the headless pipeline never blocks!)*

---

## 5. Stage 2 Gate Checklist (Before Stage 3 Execution)
- [ ] Director approves visual turnaround sheet (`harlan_reeves_turnaround.png`)
- [ ] Director confirms **strictly clean-shaven** face & **strong black coffee** mug spec
- [ ] Director confirms layered Earth field attire (rolled sage-khaki utility shirt + charcoal crew tee + unzipped navy-slate canvas vest + slate-brown ripstop chinos + chestnut lug-sole work boots + slim half-rim glasses + field watch + wedding band)
- [ ] Optional: Director drops Mixamo `.fbx` clips into `C:\Users\Samuel\Documents\Mars\Blender Toys\` (or clears procedural contrapposto IK clips)
- [ ] **Upon Gate #2 Signoff:** Hand this sheet + turnaround PNG + `human_npc_rig.gd` contract to **Astra 6.3 (`codex.exe`) → Blender 5.3.1 + MPFB2** for Stage 3 production & Forward+ QA!
