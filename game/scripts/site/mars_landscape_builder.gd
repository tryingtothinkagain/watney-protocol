class_name MarsLandscapeBuilder
extends RefCounted
## Real NASA MRO HiRISE Arcadia Planitia Martian terrain, infinite-walk streaming collider,
## and instanced fractured basalt rock builder.
##
## Data Provenance (Public Domain — NASA/JPL-Caltech/University of Arizona):
##  - Stereo DTM : DTEEC_035690_2240_035189_2240_A01 (Arcadia Planitia, 43.82184 N, 206.18077 E)
##  - Orthoimage : ESP_035690_2240_RED_C_01_ORTHO (co-registered 4096x4096 calibrated ferric albedo)
##  - Exact (x, z) -> (u, v) mapping: u = x / 8192.0 + 0.5, v = z / 8192.0 + 0.5 (+X East, +Z South)
##
## Designed for locked 144Hz @ 1440p (Forward+):
##  - Strictly flat graded outpost pad at PAD_Y (-0.02 m, matching site_builder.gd airlock ramps
##    and clearing buried circular tunnels at y = -0.16 m) with exact Block 1 (H1/H2/H3) and
##    Block 2 (H4/H5/H6, rotated 180 deg around Y at z = +30 m) basement cutouts.
##  - Strictly flat circular Starship Landing Pad + ICON Project Olympus blast-deflector apron
##    at (180.0, 0.40, 300.0), r = 36 m, blending smoothly out to r = 62 m.
##  - Seamless rectangle-to-circle concentric ring visual terrain out to 10,000 m (~61.4k tris total)
##    in 3 draw calls: TerrainNear (0..~196 m shadow-casting), TerrainMid (~196..4,154 m real HiRISE
##    detail no-shadow), TerrainFar (4,154..10,054 m horizon skirt no-shadow).
##  - Static ConcavePolygonShape3D inner collision (0..~436 m) + sliding 160x160 m HeightMapShape3D
##    outer collider (2.0 m spacing, < 0.5 ms rebuild) so the player can walk 10+ km in any direction.
##  - 1,580 curated outpost-area basalt rocks + 512 chunk-streamed far basalt rocks beyond base.

const NASA_HEIGHT_PATH: String = "res://assets/terrain/arcadia_hirise_height_rg8.png"
const NASA_ALBEDO_PATH: String = "res://assets/terrain/arcadia_hirise_albedo.jpg"
const NASA_SFS_NORMAL_PATH: String = "res://assets/terrain/arcadia_hirise_sfs_normal.png"
const NASA_META_PATH: String = "res://assets/terrain/arcadia_hirise_meta.json"
const ROCK_GLB_PATH: String = "res://assets/terrain/rocks/mars_basalt_rocks.glb"
const ROCK_SHADER_PATH: String = "res://shaders/mars_rock.gdshader"
const PBR_DIR: String = "res://assets/terrain/pbr/"
const TATAMI_DIR: String = "res://assets/textures/tatami/"

const SCULPTED_ROCK_NAMES: Array[String] = [
	"Rock_Angular_01",
	"Rock_Angular_02",
	"Rock_Ventifact_03",
	"Rock_Slab_04",
	"Rock_Pitted_05",
	"Rock_CobbleCluster_06",
]

const HIRISE_DEFAULT_WORLD_SIZE: float = 8192.0
const HIRISE_DEFAULT_MIN_ELEV: float = -50.1095
const HIRISE_DEFAULT_MAX_ELEV: float = 17.3869

const PAD_Y: float = -0.02
const PAD_SLAB_THICKNESS: float = 0.12 # top = -0.02, bottom = -0.14 (clears tunnel crown at -0.16)
# Extended flat Outpost pad covering Block 1 (H1-H3) + Block 2 (H4-H6 at z=+30) + West Roof Casting Apron (-52,+30)
const PAD_X_MIN: float = -64.0
const PAD_X_MAX: float = 54.0
const PAD_Z_MIN: float = -24.0
const PAD_Z_MAX: float = 44.0
const PAD_CX: float = -5.0
const PAD_CZ: float = 10.0
const PAD_HX: float = 59.0
const PAD_HZ: float = 34.0

# Exact H1 (-30), H2 (0), H3 (+30) exterior wall-centerline cutout dimensions from site_builder.gd
const HAB_SPACING_X: float = 30.0
const HAB_HALF_X: float = 11.15
const HAB_Z0: float = -5.25
const HAB_Z1: float = 5.65

# Exact Block 2 H4 (-30), H5 (0), H6 (+30) basement hab & oversized thermal-liner pit cutout dimensions
# (180 deg Y-rotated copies of H1-H3 at z = +30.0):
# Local +5.65 (airlock wall centerline) rotates to world B2_HAB_Z0 = 30.0 - 5.65 = 24.35 (facing South onto North Street)
# Local -5.25 (rear wall centerline)    rotates to world B2_HAB_Z1 = 30.0 - (-5.25) = 35.25
# Oversized excavation pits add B2_THERMAL_LINER_M (+1.60 m) on all 4 sides for scraped dry-topsoil thermal insulation backfill.
const B2_CENTER_Z: float = 30.0
const B2_HAB_HALF_X: float = HAB_HALF_X # 11.15
const B2_HAB_Z0: float = 24.35
const B2_HAB_Z1: float = 35.25
const B2_THERMAL_LINER_M: float = 1.60
const B2_PIT_HALF_X: float = 12.75 # B2_HAB_HALF_X + B2_THERMAL_LINER_M (25.50 m E-W; 4.50 m native ridge between pits)
const B2_PIT_Z0: float = 22.75 # B2_HAB_Z0 - B2_THERMAL_LINER_M (17.10 m North Street south of pits)
const B2_PIT_Z1: float = 36.85 # B2_HAB_Z1 + B2_THERMAL_LINER_M (7.15 m Far North Apron inside PAD_Z_MAX=44.0)

# Starship Landing Pads 1 & 2 + ICON Project Olympus 3D-Printed Blast Deflector Aprons
# Pad 1 (+180, +300): SHIP-04 (Wave 1 Pioneer Ship, Priority Refill)
# Pad 2 (+360, +300): SHIP-05 (Sol 1 Player Arrival Ship, 180 m East DOD 6055.09 ILD compliant!)
const STARSHIP_PAD_CX: float = 180.0
const STARSHIP_PAD_CZ: float = 300.0
const STARSHIP_PAD_Y: float = 0.40
const STARSHIP_PAD2_CX: float = 360.0
const STARSHIP_PAD2_CZ: float = 300.0
const STARSHIP_PAD2_Y: float = 0.40
const STARSHIP_PAD_RADIUS: float = 36.0
const STARSHIP_PAD_BLEND_RADIUS: float = 62.0
const STARSHIP_ROCK_EXCLUSION_RADIUS: float = 48.0
const ROVER_HAUL_START: Vector2 = Vector2(50.0, 28.0)
const ROVER_HAUL_END: Vector2 = Vector2(160.0, 268.0)
const ROVER_HAUL_HALF_WIDTH: float = 5.0 # 10 m-wide rock-free rover haul corridor

# Wide 10 km radius (20 km diameter) Martian horizon
const TERRAIN_RADIUS: float = 10000.0
const SHADOW_RING_DIST: float = 152.0 # outer_r ~196..206 m (strictly covers 180 m sun CSM)
const COLLISION_RING_DIST: float = 382.0 # outer_r ~436 m (encloses Starship pad + 62 m blend apron)
const MID_RING_DIST: float = 4100.0 # outer_r ~4,154 m (covers full 8,192 m NASA HiRISE tile)
const RECOMMENDED_CAMERA_FAR: float = 12000.0

const N_ANG_X: int = 64 # segments along each 108 m north/south pad edge (~1.69 m spacing)
const N_ANG_Z: int = 32 # segments along each 52 m east/west pad edge (~1.63 m spacing)
const N_ANG: int = (N_ANG_X + N_ANG_Z) * 2 # 192 angular segments
const SHADOW_RING_SPLIT: int = 42 # near shadow-casting rings (0..~196 m, 16,128 tris)
const COLLISION_RING_SPLIT: int = 68 # static inner collision boundary (0..~436 m, 26,112 tris)
const MID_RING_SPLIT: int = 140 # mid real-HiRISE detail rings (~196..4,154 m, 37,632 tris)
const N_RINGS: int = 160 # total radial rings out to ~10,054 m (61,440 tris in 3 draw calls)

# Static NASA HiRISE DTM cache (lazy-loaded once, zero .import dependency)
static var _dtm_loaded: bool = false
static var _dtm_available: bool = false
static var _dtm_w: int = 0
static var _dtm_h: int = 0
static var _dtm_world_size: float = HIRISE_DEFAULT_WORLD_SIZE
static var _dtm_inv_world: float = 1.0 / HIRISE_DEFAULT_WORLD_SIZE
static var _dtm_half_size: float = HIRISE_DEFAULT_WORLD_SIZE * 0.5
static var _dtm_min_elev: float = HIRISE_DEFAULT_MIN_ELEV
static var _dtm_max_elev: float = HIRISE_DEFAULT_MAX_ELEV
static var _dtm_elev_scale: float = (HIRISE_DEFAULT_MAX_ELEV - HIRISE_DEFAULT_MIN_ELEV) / 65535.0
static var _dtm_raw_rgb: PackedByteArray = PackedByteArray()
static var _dtm_meta: Dictionary = {}
static var _solar_terrace_base_y: float = 0.0
static var _propellant_carpet_base_y: float = 0.0
static var _albedo_tex: Texture2D = null
static var _albedo_attempted: bool = false
static var _sfs_normal_tex: Texture2D = null
static var _sfs_normal_attempted: bool = false
static var _pbr_tex_cache: Dictionary = {}
static var _sculpted_rock_cache: Array[Dictionary] = []
static var _sculpted_rock_attempted: bool = false
static var _rock_shader: Shader = null
static var _crater_ejecta_zones: Array = [] # [[cx, cz, radius], ...] parsed from arcadia_hirise_meta.json
static var _dust_puff_tex: Texture2D = null
static var _graded_pad_mat: Material = null


## Returns true if the genuine NASA MRO HiRISE Arcadia Planitia DTM loaded cleanly.
static func has_nasa_dtm() -> bool:
	_ensure_nasa_dtm_loaded()
	return _dtm_available


## Returns parsed metadata from arcadia_hirise_meta.json (landmarks, lat/lon, bounds).
static func get_nasa_dtm_meta() -> Dictionary:
	_ensure_nasa_dtm_loaded()
	return _dtm_meta


## Returns the NASA HiRISE tile world span in meters (8192.0 m).
static func get_nasa_world_size() -> float:
	_ensure_nasa_dtm_loaded()
	return _dtm_world_size


## Returns the matte mars_regolith.gdshader ShaderMaterial bound to GradedOutpostPad
## (PadSlabBatched), allowing PitSurfaceCap & AnnularThermalBackfillCollar to share
## the exact same live ShaderMaterial with 0.0 MB extra VRAM.
static func get_graded_pad_material() -> Material:
	return _graded_pad_mat


## Lazy-loads arcadia_hirise_meta.json and arcadia_hirise_height_rg8.png once into memory.
## Uses direct Image.load_from_file() with ResourceLoader fallback for identical behavior
## in Vulkan runtime and headless CLI without requiring Godot .import cache.
static func _ensure_nasa_dtm_loaded() -> void:
	if _dtm_loaded:
		return
	_dtm_loaded = true
	_dtm_available = false

	# 1. Load geospatial metadata JSON
	var meta_text := ""
	var abs_meta := ProjectSettings.globalize_path(NASA_META_PATH)
	if FileAccess.file_exists(abs_meta):
		meta_text = FileAccess.get_file_as_string(abs_meta)
	elif FileAccess.file_exists(NASA_META_PATH):
		meta_text = FileAccess.get_file_as_string(NASA_META_PATH)
	if not meta_text.is_empty():
		var parsed: Variant = JSON.parse_string(meta_text)
		if parsed is Dictionary:
			_dtm_meta = parsed as Dictionary
			_dtm_world_size = float(_dtm_meta.get("world_size_m", HIRISE_DEFAULT_WORLD_SIZE))
			_dtm_inv_world = 1.0 / maxf(_dtm_world_size, 1.0)
			_dtm_half_size = _dtm_world_size * 0.5
			_dtm_min_elev = float(_dtm_meta.get("min_elev_m", HIRISE_DEFAULT_MIN_ELEV))
			_dtm_max_elev = float(_dtm_meta.get("max_elev_m", HIRISE_DEFAULT_MAX_ELEV))
			_dtm_elev_scale = (_dtm_max_elev - _dtm_min_elev) / 65535.0
			_crater_ejecta_zones.clear()
			var landmarks: Variant = _dtm_meta.get("notable_landmarks", [])
			if landmarks is Array:
				for lm in landmarks:
					if lm is Dictionary and str(lm.get("type", "")).find("crater") >= 0:
						var lmx := float(lm.get("world_x_m", 0.0))
						var lmz := float(lm.get("world_z_m", 0.0))
						var is_bullseye := str(lm.get("type", "")) == "terraced_crater"
						var lmr := 230.0 if is_bullseye else 85.0
						_crater_ejecta_zones.append([lmx, lmz, lmr])

	# 2. Load 16-bit RG8 NASA HiRISE heightmap PNG directly (zero .import dependency)
	var img: Image = null
	var abs_h := ProjectSettings.globalize_path(NASA_HEIGHT_PATH)
	if FileAccess.file_exists(abs_h):
		img = Image.load_from_file(abs_h)
	if img == null and ResourceLoader.exists(NASA_HEIGHT_PATH):
		var loaded: Resource = ResourceLoader.load(NASA_HEIGHT_PATH)
		if loaded is Texture2D:
			img = (loaded as Texture2D).get_image()
		elif loaded is Image:
			img = loaded as Image
	if img == null:
		push_warning("MarsLandscapeBuilder: NASA HiRISE heightmap not found at %s; using procedural Arcadia fallback." % NASA_HEIGHT_PATH)
		return

	if img.is_compressed():
		img.decompress()
	if img.get_format() != Image.FORMAT_RGB8:
		img.convert(Image.FORMAT_RGB8)

	_dtm_w = img.get_width()
	_dtm_h = img.get_height()
	_dtm_raw_rgb = img.get_data()
	_dtm_available = _dtm_w >= 2 and _dtm_h >= 2 and _dtm_raw_rgb.size() >= _dtm_w * _dtm_h * 3
	if _dtm_available:
		_solar_terrace_base_y = _sample_nasa_bilinear_clamped(95.0, 3.0)
		_propellant_carpet_base_y = _sample_nasa_bilinear_clamped(245.0, 510.0)


## Loads co-registered 4096x4096 NASA HiRISE de-shaded ferric albedo texture for GPU PBR upscaling.
## Prefers direct Image.load_from_file() so freshly-generated GIS assets never hit stale .import cache,
## with ResourceLoader fallback for exported PCK builds.
static func _load_nasa_albedo_texture() -> Texture2D:
	if _albedo_attempted:
		return _albedo_tex
	_albedo_attempted = true
	var glb_cache := preload("res://scripts/core/glb_asset_cache.gd")
	_albedo_tex = glb_cache.load_compressed_texture(NASA_ALBEDO_PATH, 4096, false, false)
	return _albedo_tex


## Loads co-registered 4096x4096 NASA HiRISE Frankot-Chellappa photoclinometry (SfS) normal map.
## OpenGL tangent convention: +R = East (+X), +G = North (-Z), +B = Up (+Y), neutral [128,128,255].
static func _load_nasa_sfs_normal_texture() -> Texture2D:
	if _sfs_normal_attempted:
		return _sfs_normal_tex
	_sfs_normal_attempted = true
	var glb_cache := preload("res://scripts/core/glb_asset_cache.gd")
	_sfs_normal_tex = glb_cache.load_compressed_texture(NASA_SFS_NORMAL_PATH, 4096, false, false)
	return _sfs_normal_tex


## Deduplicated, S3TC/RGTC-compressed + mipmapped texture loader shared with MarsBermBuilder.
static func _load_image_texture_direct(
	res_path: String,
	max_dim: int = 4096,
	is_normal: bool = false
) -> Texture2D:
	var cache_key := "%s|m%d|n%d" % [res_path, max_dim, 1 if is_normal else 0]
	if _pbr_tex_cache.has(cache_key):
		return _pbr_tex_cache[cache_key]
	var glb_cache := preload("res://scripts/core/glb_asset_cache.gd")
	var tex: Texture2D = glb_cache.load_compressed_texture(res_path, max_dim, is_normal, false)
	_pbr_tex_cache[cache_key] = tex
	return tex


## Loads a photographed CC0 PBR set ({albedo, normal, rah}) from game/assets/terrain/pbr/.
static func _load_pbr_set(prefix: String) -> Dictionary:
	return {
		"albedo": _load_image_texture_direct(PBR_DIR + prefix + "_albedo.jpg", 4096, false),
		"normal": _load_image_texture_direct(PBR_DIR + prefix + "_normal.png", 4096, false),
		"rah": _load_image_texture_direct(PBR_DIR + prefix + "_rough_ao_height.png", 4096, false),
	}


## Loads a promoted public-domain NASA Mars Comfy-Tatami PBR set ({albedo, normal, rah})
## from game/assets/textures/tatami/ with mandatory BC1/S3TC basecolor+ORM & BC5/RGTC normal compression.
static func _load_tatami_pbr_set(prefix: String) -> Dictionary:
	return {
		"albedo": _load_image_texture_direct(TATAMI_DIR + prefix + "_basecolor.png", 1024, false),
		"normal": _load_image_texture_direct(TATAMI_DIR + prefix + "_normal.png", 1024, true),
		"rah": _load_image_texture_direct(TATAMI_DIR + prefix + "_rough_ao_height.png", 1024, false),
	}


## Extracts all 6 Blender 5.3.1 Cycles-baked Martian basalt rock meshes & embedded PBR maps
## directly from mars_basalt_rocks.glb via GLTFDocument (zero .import dependency).
static func _load_sculpted_rock_assets(albedo_tex: Texture2D, basalt_pbr: Dictionary) -> Array[Dictionary]:
	if _sculpted_rock_attempted:
		return _sculpted_rock_cache
	_sculpted_rock_attempted = true
	_sculpted_rock_cache.clear()

	if _rock_shader == null and ResourceLoader.exists(ROCK_SHADER_PATH):
		_rock_shader = ResourceLoader.load(ROCK_SHADER_PATH) as Shader

	var glb_cache := preload("res://scripts/core/glb_asset_cache.gd")
	var glb_root: Node3D = glb_cache.instantiate_glb(ROCK_GLB_PATH, glb_cache.DEFAULT_MAX_TEXTURE_DIM)
	if glb_root == null:
		push_warning("MarsLandscapeBuilder: Failed to load mars_basalt_rocks.glb; using procedural rocks.")
		return _sculpted_rock_cache

	var found_by_name: Dictionary = {}
	for ch in glb_root.get_children():
		if ch is MeshInstance3D:
			var mi := ch as MeshInstance3D
			if mi.mesh != null:
				found_by_name[mi.name] = mi.mesh

	var has_micro: bool = basalt_pbr.get("albedo") != null and basalt_pbr.get("normal") != null and basalt_pbr.get("rah") != null

	for rname: String in SCULPTED_ROCK_NAMES:
		if not found_by_name.has(rname):
			continue
		var m: Mesh = found_by_name[rname]
		var aabb := m.get_aabb()
		var src_mat: Material = m.surface_get_material(0) if m.get_surface_count() > 0 else null
		var rock_mat: Material = null

		if _rock_shader != null:
			var sm := ShaderMaterial.new()
			sm.shader = _rock_shader
			if src_mat is StandardMaterial3D:
				var std := src_mat as StandardMaterial3D
				if std.albedo_texture != null:
					sm.set_shader_parameter("baked_albedo_tex", std.albedo_texture)
					sm.set_shader_parameter("has_baked_albedo", true)
				if std.normal_texture != null:
					sm.set_shader_parameter("baked_normal_tex", std.normal_texture)
					sm.set_shader_parameter("has_baked_normal", true)
				var orm_tex: Texture2D = std.roughness_texture if std.roughness_texture != null else std.ao_texture
				if orm_tex != null:
					sm.set_shader_parameter("baked_orm_tex", orm_tex)
					sm.set_shader_parameter("has_baked_orm", true)
			if has_micro:
				sm.set_shader_parameter("micro_basalt_albedo", basalt_pbr["albedo"])
				sm.set_shader_parameter("micro_basalt_normal", basalt_pbr["normal"])
				sm.set_shader_parameter("micro_basalt_rah", basalt_pbr["rah"])
				sm.set_shader_parameter("has_micro_basalt", true)
			if albedo_tex != null:
				sm.set_shader_parameter("hirise_albedo_tex", albedo_tex)
				sm.set_shader_parameter("has_hirise_albedo", true)
				sm.set_shader_parameter("hirise_world_size", _dtm_world_size)
			sm.set_shader_parameter("haze_start", 380.0)
			sm.set_shader_parameter("haze_end", 9600.0)
			# Cobble clusters sit low in dust -> slightly stronger skirt & top dust anchoring
			if rname == "Rock_CobbleCluster_06":
				sm.set_shader_parameter("skirt_dust_strength", 0.90)
				sm.set_shader_parameter("top_dust_strength", 0.65)
			rock_mat = sm
		else:
			rock_mat = src_mat if src_mat != null else _make_basalt_rock_material()

		_sculpted_rock_cache.append({
			"name": rname,
			"mesh": m,
			"material": rock_mat,
			"min_y": aabb.position.y,
			"max_y": aabb.position.y + aabb.size.y,
			"half_h": aabb.size.y * 0.5,
			"radius": maxf(aabb.size.x, aabb.size.z) * 0.5,
		})

	glb_root.free()
	return _sculpted_rock_cache


## Computes deterministic crater ejecta blanket boulder boost [1.0..2.35] from real NASA craters.
static func compute_crater_ejecta_boost(x: float, z: float) -> float:
	var best := 1.0
	for c: Array in _crater_ejecta_zones:
		var dx := x - float(c[0])
		var dz := z - float(c[1])
		var cr := float(c[2])
		var max_r := cr * 2.15
		var d2 := dx * dx + dz * dz
		if d2 < max_r * max_r:
			var u := sqrt(d2) / cr
			# Peaks along crater rim & proximal ejecta blanket (0.65..1.85 r_crater)
			var rim_ring := exp(-pow((u - 1.08) / 0.52, 2.0))
			var boost := 1.0 + 1.35 * rim_ring * (1.0 - _smoothstep(1.65, 2.15, u))
			best = maxf(best, boost)
	return best


## Exact 16-bit bilinear sample of the cached NASA HiRISE RG8 heightmap (clamped to tile bounds).
## Pixel centers align 1:1 with GPU texture() UVs: u = x / world_size + 0.5, v = z / world_size + 0.5.
static func _sample_nasa_bilinear_clamped(x: float, z: float) -> float:
	var u := x * _dtm_inv_world + 0.5
	var v := z * _dtm_inv_world + 0.5
	var max_x := _dtm_w - 1
	var max_y := _dtm_h - 1
	var fx := clampf(u * float(_dtm_w) - 0.5, 0.0, float(max_x))
	var fy := clampf(v * float(_dtm_h) - 0.5, 0.0, float(max_y))
	var ix0 := int(fx)
	var iy0 := int(fy)
	var ix1 := mini(ix0 + 1, max_x)
	var iy1 := mini(iy0 + 1, max_y)
	var tx := fx - float(ix0)
	var ty := fy - float(iy0)

	var w := _dtm_w
	var row0 := iy0 * w
	var row1 := iy1 * w
	var o00 := (row0 + ix0) * 3
	var o10 := (row0 + ix1) * 3
	var o01 := (row1 + ix0) * 3
	var o11 := (row1 + ix1) * 3

	var h00 := float((_dtm_raw_rgb[o00] << 8) | _dtm_raw_rgb[o00 + 1])
	var h10 := float((_dtm_raw_rgb[o10] << 8) | _dtm_raw_rgb[o10 + 1])
	var h01 := float((_dtm_raw_rgb[o01] << 8) | _dtm_raw_rgb[o01 + 1])
	var h11 := float((_dtm_raw_rgb[o11] << 8) | _dtm_raw_rgb[o11 + 1])

	var hx0 := h00 + (h10 - h00) * tx
	var hx1 := h01 + (h11 - h01) * tx
	var h16 := hx0 + (hx1 - hx0) * ty
	return _dtm_min_elev + h16 * _dtm_elev_scale


## Smooth low-frequency Arcadia Planitia plains continuation beyond the ±4,096 m HiRISE tile
## out to 10+ km so the player can walk forever with zero edge, cliff, or 144Hz frame hitch.
static func _outer_arcadia_plains(x: float, z: float) -> float:
	var h := (
		7.2 * sin(x * 0.00145 + z * 0.00082 + 0.6)
		+ 5.4 * cos(x * 0.00073 - z * 0.00168 + 1.9)
		+ 2.8 * sin(x * 0.00385 - z * 0.00241 - 0.8)
		+ 1.6 * cos(x * 0.00290 + z * 0.00435 + 2.4)
		+ 0.65 * sin(x * 0.0112 + z * 0.0079) * cos(x * 0.0068 - z * 0.0124)
	)
	# Subtle distant regional basin rim rise past 6.2 km for a grounded 10 km Martian skyline
	var r := sqrt(x * x + z * z)
	if r > 6200.0:
		var ang := atan2(z, x)
		var ridge_wave := 0.55 + 0.22 * sin(ang * 2.0 + 0.7) + 0.15 * cos(ang * 3.0 - 1.2) + 0.08 * sin(ang * 5.0 + 2.1)
		h += 42.0 * ridge_wave * _smoothstep(6200.0, 9600.0, r)
	return h


## Sample exact deterministic Martian terrain elevation (world Y) at any world (x, z).
##  - Strictly returns PAD_Y (-0.02) everywhere inside main outpost pad x in [-64, +54], z in [-24, +44].
##  - Strictly returns STARSHIP_PAD_Y (0.40) everywhere inside r <= 36 m of (180.0, 300.0).
##  - Uses genuine 16-bit bilinear NASA MRO HiRISE Arcadia Planitia elevations over ±4,096 m,
##    seamlessly continuing across Arcadia Planitia rolling plains out to 10+ km.
static func sample_terrain_height(x: float, z: float) -> float:
	if not _dtm_loaded:
		_ensure_nasa_dtm_loaded()

	# 1. Strictly flat graded main outpost pad (H1/H2/H3, EVA ramps, buried tunnels)
	if x >= PAD_X_MIN and x <= PAD_X_MAX and z >= PAD_Z_MIN and z <= PAD_Z_MAX:
		return PAD_Y

	# 2. Strictly flat circular Starship Landing Pads 1 & 2 + ICON Project Olympus blast-deflector aprons
	var sp_dx := x - STARSHIP_PAD_CX
	var sp_dz := z - STARSHIP_PAD_CZ
	var sp_d2 := sp_dx * sp_dx + sp_dz * sp_dz
	if sp_d2 <= STARSHIP_PAD_RADIUS * STARSHIP_PAD_RADIUS:
		return STARSHIP_PAD_Y
	var sp2_dx := x - STARSHIP_PAD2_CX
	var sp2_dz := z - STARSHIP_PAD2_CZ
	var sp2_d2 := sp2_dx * sp2_dx + sp2_dz * sp2_dz
	if sp2_d2 <= STARSHIP_PAD_RADIUS * STARSHIP_PAD_RADIUS:
		return STARSHIP_PAD2_Y

	# 3. Real NASA MRO HiRISE stereo elevation (with seamless C1 outer continuation past ±4,096 m)
	var terrain_y: float
	if _dtm_available:
		var edge_dist := maxf(absf(x), absf(z))
		var nasa_h := _sample_nasa_bilinear_clamped(x, z)
		if edge_dist <= _dtm_half_size - 176.0:
			# 100% pure unmodified NASA HiRISE data (preserves all 8 landmarks including East Escarpment!)
			terrain_y = nasa_h
		else:
			var ext_t := _smoothstep(_dtm_half_size - 176.0, _dtm_half_size, edge_dist)
			var far_t := _smoothstep(_dtm_half_size, _dtm_half_size + 2200.0, edge_dist)
			var outer_h := _outer_arcadia_plains(x, z)
			var blend_w := ext_t * 0.42 + far_t * 0.58
			terrain_y = lerpf(nasa_h, nasa_h * 0.25 + outer_h, blend_w)
	else:
		terrain_y = _outer_arcadia_plains(x, z)

	# 4. Gentle East Solar Farm Terrace smoothing (x in [70, 120], z in [-18, +24]) so ROSA rows <= 1.5 deg
	if x > 48.0 and x < 142.0 and z > -40.0 and z < 46.0:
		var s_qx := maxf(absf(x - 95.0) - 25.0, 0.0)
		var s_qz := maxf(absf(z - 3.0) - 21.0, 0.0)
		var s_dist := sqrt(s_qx * s_qx + s_qz * s_qz)
		if s_dist < 20.0:
			var s_flat := 1.0 - _smoothstep(0.0, 20.0, s_dist)
			terrain_y = lerpf(terrain_y, _solar_terrace_base_y, s_flat * 0.85)

	# 4B. CON-EXC-01 LANCE-graded 4.60 ha Propellant Solar Carpet Terrace (X in [126..364], Z in [406..614])
	# Smoothly graded flat prior to unrolling thin-film IMM3J blankets (26 m C1 outer blend skirt!)
	if x > 98.0 and x < 392.0 and z > 378.0 and z < 642.0:
		var c_qx := maxf(absf(x - 245.0) - 120.0, 0.0)
		var c_qz := maxf(absf(z - 510.0) - 105.0, 0.0)
		var c_dist := sqrt(c_qx * c_qx + c_qz * c_qz)
		if c_dist < 26.0:
			var c_flat := 1.0 - _smoothstep(0.0, 26.0, c_dist)
			terrain_y = lerpf(terrain_y, _propellant_carpet_base_y, c_flat)

	# 5. Smooth C1 blend off the main outpost pad (0..36 m)
	var qx := maxf(absf(x - PAD_CX) - PAD_HX, 0.0)
	var qz := maxf(absf(z - PAD_CZ) - PAD_HZ, 0.0)
	var pad_dist := sqrt(qx * qx + qz * qz)
	if pad_dist < 36.0:
		var pad_blend := _smoothstep(0.0, 36.0, pad_dist)
		terrain_y = lerpf(PAD_Y, terrain_y, pad_blend)

	# 6. Smooth C1 blend off circular Starship Landing Pads 1 & 2 (36..62 m)
	if sp_d2 < STARSHIP_PAD_BLEND_RADIUS * STARSHIP_PAD_BLEND_RADIUS:
		var sp_dist := sqrt(sp_d2)
		var sp_t := _smoothstep(STARSHIP_PAD_RADIUS, STARSHIP_PAD_BLEND_RADIUS, sp_dist)
		terrain_y = lerpf(STARSHIP_PAD_Y, terrain_y, sp_t)
	if sp2_d2 < STARSHIP_PAD_BLEND_RADIUS * STARSHIP_PAD_BLEND_RADIUS:
		var sp2_dist := sqrt(sp2_d2)
		var sp2_t := _smoothstep(STARSHIP_PAD_RADIUS, STARSHIP_PAD_BLEND_RADIUS, sp2_dist)
		terrain_y = lerpf(STARSHIP_PAD2_Y, terrain_y, sp2_t)

	return terrain_y


## Analytical surface normal at world (x, z) via central finite differences.
static func sample_terrain_normal(x: float, z: float, eps: float = 0.5) -> Vector3:
	if x >= PAD_X_MIN + eps and x <= PAD_X_MAX - eps and z >= PAD_Z_MIN + eps and z <= PAD_Z_MAX - eps:
		return Vector3.UP
	var sp_dx := x - STARSHIP_PAD_CX
	var sp_dz := z - STARSHIP_PAD_CZ
	var sp_inner := maxf(STARSHIP_PAD_RADIUS - eps, 0.0)
	if sp_dx * sp_dx + sp_dz * sp_dz <= sp_inner * sp_inner:
		return Vector3.UP
	var sp2_dx := x - STARSHIP_PAD2_CX
	var sp2_dz := z - STARSHIP_PAD2_CZ
	if sp2_dx * sp2_dx + sp2_dz * sp2_dz <= sp_inner * sp_inner:
		return Vector3.UP
	var hl := sample_terrain_height(x - eps, z)
	var hr := sample_terrain_height(x + eps, z)
	var hd := sample_terrain_height(x, z - eps)
	var hu := sample_terrain_height(x, z + eps)
	return Vector3(hl - hr, 2.0 * eps, hd - hu).normalized()


## Build the complete NASA HiRISE Arcadia Planitia landscape:
##  - Binds real 4096x4096 NASA HiRISE orbital albedo onto regolith_mat
##  - Graded flat outpost pad with exact Block 1 (H1/H2/H3) & Block 2 (H4/H5/H6) basement cutouts + BoxShape3D colliders
##  - Seamless 10 km radial concentric-ring terrain in 3 draw calls (Near/Mid/Far)
##  - Static inner ConcavePolygonShape3D collision (0..~436 m) + MarsTerrainStreamer for
##    infinite-walk dynamic HeightMapShape3D collision & chunk-streamed far basalt rocks
##  - 1,580 curated outpost-area fractured basalt rocks across 3 MultiMeshInstance3D tiers
static func build_landscape(parent: Node3D, regolith_mat: ShaderMaterial) -> Dictionary:
	_ensure_nasa_dtm_loaded()
	_graded_pad_mat = regolith_mat

	var albedo_tex := _load_nasa_albedo_texture()
	var sfs_normal_tex := _load_nasa_sfs_normal_texture()
	var sand_pbr := _load_pbr_set("sand_ripples")
	var gravel_pbr := _load_pbr_set("gravel_regolith")
	var silt_pbr := _load_pbr_set("silt_crust")
	# Promoted NASA Mars Comfy-Tatami PBR sets (1024x1024, BC1 basecolor/RAH + BC5/RGTC normal via GlbAssetCache):
	#  - mars_arcadia_regolith_dust (PIA19677) -> close-range fine Martian regolith grain/dust detail
	#  - mars_layered_bedrock       (PIA25659) -> steep crater wall / gully stratified Mars bedrock
	#  - mars_vesicular_basalt      (PIA24728) -> pitted vesicular volcanic basalt on scattered boulders (replaces basalt_rock)
	var tatami_dust_pbr := _load_tatami_pbr_set("mars_arcadia_regolith_dust")
	var tatami_bedrock_pbr := _load_tatami_pbr_set("mars_layered_bedrock")
	var basalt_pbr := _load_tatami_pbr_set("mars_vesicular_basalt")
	if basalt_pbr["albedo"] == null or basalt_pbr["normal"] == null or basalt_pbr["rah"] == null:
		basalt_pbr = _load_pbr_set("basalt_rock")

	var has_pbr_detail: bool = (
		sand_pbr["albedo"] != null and sand_pbr["normal"] != null and sand_pbr["rah"] != null
		and gravel_pbr["albedo"] != null and gravel_pbr["normal"] != null and gravel_pbr["rah"] != null
		and silt_pbr["albedo"] != null and silt_pbr["normal"] != null and silt_pbr["rah"] != null
	)
	var has_tatami_dust: bool = (
		tatami_dust_pbr["albedo"] != null
		and tatami_dust_pbr["normal"] != null
		and tatami_dust_pbr["rah"] != null
	)
	var has_tatami_bedrock: bool = (
		tatami_bedrock_pbr["albedo"] != null
		and tatami_bedrock_pbr["normal"] != null
		and tatami_bedrock_pbr["rah"] != null
	)

	# Bind genuine 4K NASA HiRISE albedo + SfS normals + CC0 ground PBR + promoted NASA Tatami PBR sets
	if regolith_mat != null:
		if albedo_tex != null:
			regolith_mat.set_shader_parameter("hirise_albedo_tex", albedo_tex)
			regolith_mat.set_shader_parameter("has_hirise_albedo", true)
			regolith_mat.set_shader_parameter("hirise_world_size", _dtm_world_size)
		else:
			regolith_mat.set_shader_parameter("has_hirise_albedo", false)
		if sfs_normal_tex != null:
			regolith_mat.set_shader_parameter("hirise_sfs_normal_tex", sfs_normal_tex)
			regolith_mat.set_shader_parameter("has_hirise_sfs_normal", true)
		else:
			regolith_mat.set_shader_parameter("has_hirise_sfs_normal", false)
		if has_pbr_detail:
			regolith_mat.set_shader_parameter("sand_albedo_tex", sand_pbr["albedo"])
			regolith_mat.set_shader_parameter("sand_normal_tex", sand_pbr["normal"])
			regolith_mat.set_shader_parameter("sand_rah_tex", sand_pbr["rah"])
			regolith_mat.set_shader_parameter("gravel_albedo_tex", gravel_pbr["albedo"])
			regolith_mat.set_shader_parameter("gravel_normal_tex", gravel_pbr["normal"])
			regolith_mat.set_shader_parameter("gravel_rah_tex", gravel_pbr["rah"])
			regolith_mat.set_shader_parameter("silt_albedo_tex", silt_pbr["albedo"])
			regolith_mat.set_shader_parameter("silt_normal_tex", silt_pbr["normal"])
			regolith_mat.set_shader_parameter("silt_rah_tex", silt_pbr["rah"])
			regolith_mat.set_shader_parameter("has_pbr_detail", true)
		else:
			regolith_mat.set_shader_parameter("has_pbr_detail", false)
		if has_tatami_dust:
			regolith_mat.set_shader_parameter("tatami_dust_albedo_tex", tatami_dust_pbr["albedo"])
			regolith_mat.set_shader_parameter("tatami_dust_normal_tex", tatami_dust_pbr["normal"])
			regolith_mat.set_shader_parameter("tatami_dust_rah_tex", tatami_dust_pbr["rah"])
			regolith_mat.set_shader_parameter("has_tatami_dust", true)
		else:
			regolith_mat.set_shader_parameter("has_tatami_dust", false)
		if has_tatami_bedrock:
			regolith_mat.set_shader_parameter("tatami_bedrock_albedo_tex", tatami_bedrock_pbr["albedo"])
			regolith_mat.set_shader_parameter("tatami_bedrock_normal_tex", tatami_bedrock_pbr["normal"])
			regolith_mat.set_shader_parameter("tatami_bedrock_rah_tex", tatami_bedrock_pbr["rah"])
			regolith_mat.set_shader_parameter("has_tatami_bedrock", true)
		else:
			regolith_mat.set_shader_parameter("has_tatami_bedrock", false)
		regolith_mat.set_shader_parameter("pad_x_center", PAD_CX)
		regolith_mat.set_shader_parameter("pad_x_half", PAD_HX)
		regolith_mat.set_shader_parameter("pad_z_min", PAD_Z_MIN)
		regolith_mat.set_shader_parameter("pad_z_max", PAD_Z_MAX)
		regolith_mat.set_shader_parameter("haze_start", 380.0)
		regolith_mat.set_shader_parameter("haze_end", 9600.0)

	var root := Node3D.new()
	root.name = "MarsLandscape"
	parent.add_child(root)

	# 1. Graded outpost pad with exact Block 1 (H1/H2/H3) & Block 2 (H4/H5/H6) basement cutouts (matches site_builder.gd)
	var pad_root := _build_graded_pad(root, regolith_mat)

	# 2. Concentric rectangle-to-circle 10 km horizon terrain mesh + static inner collision
	var terrain_info := _build_horizon_terrain(root, regolith_mat)

	# 3. Sculpted Blender 5.3.1 Cycles-baked Martian basalt rocks + dusty-top mars_rock.gdshader
	var sculpted_rocks := _load_sculpted_rock_assets(albedo_tex, basalt_pbr)
	var rock_assets: Array[Dictionary] = sculpted_rocks
	var using_sculpted := sculpted_rocks.size() >= 6
	if not using_sculpted:
		var fallback_mat := _make_basalt_rock_material()
		var fallback_meshes := _make_basalt_rock_meshes()
		rock_assets = []
		for fi in range(6):
			var fm: ArrayMesh = fallback_meshes[fi % fallback_meshes.size()]
			var faabb := fm.get_aabb()
			rock_assets.append({
				"name": SCULPTED_ROCK_NAMES[fi],
				"mesh": fm,
				"material": fallback_mat,
				"min_y": faabb.position.y,
				"max_y": faabb.position.y + faabb.size.y,
				"half_h": faabb.size.y * 0.5,
				"radius": maxf(faabb.size.x, faabb.size.z) * 0.5,
			})

	var rocks_root := Node3D.new()
	rocks_root.name = "BasaltRockFields"
	root.add_child(rocks_root)

	# 4. Ultra-subtle ground-hugging Martian saltation dust veils (GPUParticles3D, 1 draw call, auto-muted indoors)
	var dust_particles := _build_wind_dust_particles(root)

	# 5. Walk-until-O2-runs-out streaming outer collider, 2-tier 1,024 m visual clipmap,
	#    and unified 6-draw-call fixed-slot rock pool (ZERO teleportation anywhere on Mars!)
	var streamer := MarsTerrainStreamer.new()
	streamer.name = "MarsTerrainStreamer"
	root.add_child(streamer)
	streamer.setup(
		regolith_mat,
		rocks_root,
		rock_assets,
		dust_particles,
		terrain_info["polar_grid"],
		fill_heightmap_patch,
		sample_terrain_height,
		sample_terrain_normal,
		_is_rock_excluded,
		compute_crater_ejecta_boost
	)
	# Immediately prime the outpost rock window so Main Menu Cam 01 & static inspections see crisp rocks at t=0
	streamer.update_for_position(Vector3(0.0, 1.7, 14.0), true)

	var rock_shader_mats: Array[ShaderMaterial] = []
	for ra: Dictionary in rock_assets:
		if ra["material"] is ShaderMaterial:
			rock_shader_mats.append(ra["material"] as ShaderMaterial)

	return {
		"root": root,
		"terrain_mesh": terrain_info["near_mesh"],
		"terrain_mid_mesh": terrain_info["mid_mesh"],
		"terrain_far_mesh": terrain_info["far_mesh"],
		"pad_root": pad_root,
		"pad_material": regolith_mat,
		"collision_body": terrain_info["collision_body"],
		"rocks_root": rocks_root,
		"streamer": streamer,
		"dust_particles": dust_particles,
		"height_fn": sample_terrain_height,
		"normal_fn": sample_terrain_normal,
		"pad_y": PAD_Y,
		"terrain_radius": TERRAIN_RADIUS,
		"recommended_camera_far": RECOMMENDED_CAMERA_FAR,
		"has_nasa_dtm": _dtm_available,
		"has_pbr_detail": has_pbr_detail,
		"has_sculpted_rocks": using_sculpted,
		"sculpted_rock_count": sculpted_rocks.size(),
		"rock_shader_mats": rock_shader_mats,
		"nasa_world_size": _dtm_world_size,
		"nasa_meta": _dtm_meta,
	}


# ---------------------------------------------------------------------------
# 1. FLAT GRADED OUTPOST PAD WITH EXACT BLOCK 1 (H1-H3) & BLOCK 2 (H4-H6) CUTOUTS
# ---------------------------------------------------------------------------

static func _build_graded_pad(root: Node3D, regolith_mat: ShaderMaterial) -> Node3D:
	_graded_pad_mat = regolith_mat
	var pad_root := Node3D.new()
	pad_root.name = "GradedOutpostPad"
	if regolith_mat != null:
		pad_root.set_meta("pad_material", regolith_mat)
	root.add_child(pad_root)

	var ground_yc := PAD_Y - PAD_SLAB_THICKNESS * 0.5 # -0.08 m (top=-0.02, bottom=-0.14)
	var full_w := PAD_X_MAX - PAD_X_MIN
	var full_xc := (PAD_X_MIN + PAD_X_MAX) * 0.5
	var slabs: Array = [
		# Full-width South Apron spanning [PAD_Z_MIN .. HAB_Z0] ([-24.0 .. -5.25])
		[
			Vector3(full_w, PAD_SLAB_THICKNESS, HAB_Z0 - PAD_Z_MIN),
			Vector3(full_xc, ground_yc, (PAD_Z_MIN + HAB_Z0) * 0.5),
		],
		# Full-width North Street Strip between Block 1 and Block 2 oversized pits [HAB_Z1 .. B2_PIT_Z0] ([5.65 .. 22.75])
		[
			Vector3(full_w, PAD_SLAB_THICKNESS, B2_PIT_Z0 - HAB_Z1),
			Vector3(full_xc, ground_yc, (HAB_Z1 + B2_PIT_Z0) * 0.5),
		],
		# Full-width Far North Apron north of Block 2 oversized pits [B2_PIT_Z1 .. PAD_Z_MAX] ([36.85 .. 44.0])
		[
			Vector3(full_w, PAD_SLAB_THICKNESS, PAD_Z_MAX - B2_PIT_Z1),
			Vector3(full_xc, ground_yc, (B2_PIT_Z1 + PAD_Z_MAX) * 0.5),
		],
	]

	# Block 1 (H1/H2/H3) between-hab strips spanning z in [HAB_Z0 .. HAB_Z1] ([-5.25 .. +5.65])
	var mid_zc := (HAB_Z0 + HAB_Z1) * 0.5
	var mid_dz := HAB_Z1 - HAB_Z0
	var x_strips: Array = [
		[PAD_X_MIN, -HAB_SPACING_X - HAB_HALF_X],
		[-HAB_SPACING_X + HAB_HALF_X, -HAB_HALF_X],
		[HAB_HALF_X, HAB_SPACING_X - HAB_HALF_X],
		[HAB_SPACING_X + HAB_HALF_X, PAD_X_MAX],
	]
	for s: Array in x_strips:
		var sx0: float = s[0]
		var sx1: float = s[1]
		slabs.append([
			Vector3(sx1 - sx0, PAD_SLAB_THICKNESS, mid_dz),
			Vector3((sx0 + sx1) * 0.5, ground_yc, mid_zc),
		])

	# Block 2 (H4/H5/H6, rotated 180 deg around Y at z = +30.0) between-pit strips
	# spanning z in [B2_PIT_Z0 .. B2_PIT_Z1] ([22.75 .. 36.85]), leaving 3 oversized (+1.60 m thermal-liner)
	# basement pit cutouts: H4 [-42.75..-17.25], H5 [-12.75..+12.75], H6 [+17.25..+42.75]
	var b2_zc := (B2_PIT_Z0 + B2_PIT_Z1) * 0.5
	var b2_dz := B2_PIT_Z1 - B2_PIT_Z0
	var b2_x_strips: Array = [
		[PAD_X_MIN, -HAB_SPACING_X - B2_PIT_HALF_X],
		[-HAB_SPACING_X + B2_PIT_HALF_X, -B2_PIT_HALF_X],
		[B2_PIT_HALF_X, HAB_SPACING_X - B2_PIT_HALF_X],
		[HAB_SPACING_X + B2_PIT_HALF_X, PAD_X_MAX],
	]
	for s: Array in b2_x_strips:
		var sx0: float = s[0]
		var sx1: float = s[1]
		slabs.append([
			Vector3(sx1 - sx0, PAD_SLAB_THICKNESS, b2_dz),
			Vector3((sx0 + sx1) * 0.5, ground_yc, b2_zc),
		])

	var pad_body := StaticBody3D.new()
	pad_body.name = "PadCollision"
	pad_body.collision_layer = 1
	pad_body.collision_mask = 0
	pad_root.add_child(pad_body)

	# Batch all 11 graded pad slabs into a single ArrayMesh (1 draw call total)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for slab: Array in slabs:
		var sz: Vector3 = slab[0]
		var pos: Vector3 = slab[1]
		var bm := BoxMesh.new()
		bm.size = sz
		st.append_from(bm, 0, Transform3D(Basis.IDENTITY, pos))

		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = sz
		cs.shape = bs
		cs.position = pos
		pad_body.add_child(cs)

	var pad_mi := MeshInstance3D.new()
	pad_mi.name = "PadSlabBatched"
	pad_mi.mesh = st.commit()
	pad_mi.material_override = regolith_mat
	# Flat graded ground never casts legitimate shadows upward; shadow OFF eliminates CSM self-shadow acne!
	pad_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pad_root.add_child(pad_mi)

	return pad_root


# ---------------------------------------------------------------------------
# 2. SEAMLESS 10 KM RECTANGLE-TO-CIRCLE HORIZON TERRAIN & INNER COLLISION
# ---------------------------------------------------------------------------

static func _compute_ring_distances() -> PackedFloat32Array:
	var dists := PackedFloat32Array()
	dists.resize(N_RINGS + 1)

	# Segment A: rings 0..COLLISION_RING_SPLIT (0..382 m -> outer_r ~436 m)
	# Dense ~1.65 m spacing at pad edge -> ~9.6 m at 382 m (smooth over Starship pad & blend)
	var a_near := 1.65
	var n_col := float(COLLISION_RING_SPLIT)
	var b_near := (COLLISION_RING_DIST - a_near * n_col) / (n_col * n_col)
	for i in range(COLLISION_RING_SPLIT + 1):
		var fi := float(i)
		dists[i] = a_near * fi + b_near * fi * fi

	# Segment B: rings COLLISION_RING_SPLIT..MID_RING_SPLIT (382..4,100 m across full NASA HiRISE tile)
	var n_mid := float(MID_RING_SPLIT - COLLISION_RING_SPLIT)
	var slope_col := a_near + 2.0 * b_near * n_col # exact C1 spacing continuity
	var rem_mid := MID_RING_DIST - COLLISION_RING_DIST
	var m1 := slope_col * n_mid
	var m2 := rem_mid - m1
	for j in range(1, MID_RING_SPLIT - COLLISION_RING_SPLIT + 1):
		var t := float(j) / n_mid
		dists[COLLISION_RING_SPLIT + j] = COLLISION_RING_DIST + m1 * t + m2 * t * t

	# Segment C: rings MID_RING_SPLIT..N_RINGS (4,100..10,000 m horizon skirt)
	var n_far := float(N_RINGS - MID_RING_SPLIT)
	var slope_mid := (m1 + 2.0 * m2) / n_mid # exact C1 spacing continuity
	var rem_far := TERRAIN_RADIUS - MID_RING_DIST
	var f1 := slope_mid * n_far
	var f2 := rem_far - f1
	for k in range(1, N_RINGS - MID_RING_SPLIT + 1):
		var t := float(k) / n_far
		dists[MID_RING_SPLIT + k] = MID_RING_DIST + f1 * t + f2 * t * t

	return dists


static func _compute_pad_perimeter_points() -> PackedVector2Array:
	# Walk pad boundary [-54,+54] x [-24,+28] clockwise when viewed from +Y (+X right, +Z down):
	# NE (+54,+28) -> NW (-54,+28) -> SW (-54,-24) -> SE (+54,-24) -> back to NE
	var pts := PackedVector2Array()
	pts.resize(N_ANG)
	var idx := 0
	for i in range(N_ANG_X):
		var t := float(i) / float(N_ANG_X)
		pts[idx] = Vector2(lerpf(PAD_X_MAX, PAD_X_MIN, t), PAD_Z_MAX)
		idx += 1
	for i in range(N_ANG_Z):
		var t := float(i) / float(N_ANG_Z)
		pts[idx] = Vector2(PAD_X_MIN, lerpf(PAD_Z_MAX, PAD_Z_MIN, t))
		idx += 1
	for i in range(N_ANG_X):
		var t := float(i) / float(N_ANG_X)
		pts[idx] = Vector2(lerpf(PAD_X_MIN, PAD_X_MAX, t), PAD_Z_MIN)
		idx += 1
	for i in range(N_ANG_Z):
		var t := float(i) / float(N_ANG_Z)
		pts[idx] = Vector2(PAD_X_MAX, lerpf(PAD_Z_MIN, PAD_Z_MAX, t))
		idx += 1
	return pts


static func _build_horizon_terrain(root: Node3D, regolith_mat: ShaderMaterial) -> Dictionary:
	var ring_dists := _compute_ring_distances()
	var perim := _compute_pad_perimeter_points()

	var total_verts := (N_RINGS + 1) * N_ANG
	var verts := PackedVector3Array()
	verts.resize(total_verts)
	var normals := PackedVector3Array()
	normals.resize(total_verts)
	var uvs := PackedVector2Array()
	uvs.resize(total_verts)

	# Precompute radial ray directions & starting radii from pad center (0, 2)
	var ray_dirs := PackedVector2Array()
	var ray_r0 := PackedFloat32Array()
	ray_dirs.resize(N_ANG)
	ray_r0.resize(N_ANG)
	var pad_center := Vector2(PAD_CX, PAD_CZ)
	for k in range(N_ANG):
		var rel := perim[k] - pad_center
		var r0 := rel.length()
		ray_r0[k] = r0
		ray_dirs[k] = rel / maxf(r0, 0.0001)

	# Populate all concentric ring vertex positions & elevations out to 10 km
	for r_idx in range(N_RINGS + 1):
		var d := ring_dists[r_idx]
		var circle_t := _smoothstep(0.0, 260.0, d)
		var row_off := r_idx * N_ANG
		for k in range(N_ANG):
			var px: float
			var pz: float
			var py: float
			if r_idx == 0:
				px = perim[k].x
				pz = perim[k].y
				py = PAD_Y
			else:
				var r_start := ray_r0[k]
				var r_cur := lerpf(r_start + d, PAD_HX + d, circle_t)
				var dir := ray_dirs[k]
				px = PAD_CX + dir.x * r_cur
				pz = PAD_CZ + dir.y * r_cur
				py = sample_terrain_height(px, pz)
			verts[row_off + k] = Vector3(px, py, pz)
			uvs[row_off + k] = Vector2(px * 0.01, pz * 0.01)
			normals[row_off + k] = Vector3.ZERO

	# Accumulate smooth area-weighted vertex normals across the entire unified grid
	# (guarantees 100% seamless shading across Near/Mid/Far mesh splits)
	for r_idx in range(N_RINGS):
		var row0 := r_idx * N_ANG
		var row1 := (r_idx + 1) * N_ANG
		for k in range(N_ANG):
			var k1 := (k + 1) % N_ANG
			var i00 := row0 + k
			var i10 := row1 + k
			var i11 := row1 + k1
			var i01 := row0 + k1

			var p00 := verts[i00]
			var p10 := verts[i10]
			var p11 := verts[i11]
			var p01 := verts[i01]

			# Godot CW front-face normal: (p2 - p0).cross(p1 - p0) points +Y UP
			var n1 := (p11 - p00).cross(p10 - p00)
			normals[i00] += n1
			normals[i10] += n1
			normals[i11] += n1

			var n2 := (p01 - p00).cross(p11 - p00)
			normals[i00] += n2
			normals[i11] += n2
			normals[i01] += n2

	for i in range(total_verts):
		if i < N_ANG:
			# Exact C1 vertical normal along the flat graded pad perimeter seam
			normals[i] = Vector3.UP
		else:
			var n := normals[i]
			normals[i] = n.normalized() if n.length_squared() > 1e-10 else Vector3.UP

	# 3 clean visual shells (total 3 draw calls for 10 km radius Martian horizon!):
	# - TerrainNear (0..SHADOW_RING_SPLIT, ~0..196 m, shadow-casting ON for 180 m sun CSM)
	# - TerrainMid  (SHADOW_RING_SPLIT..MID_RING_SPLIT, ~196..4,154 m, real NASA HiRISE detail, shadow OFF)
	# - TerrainFar  (MID_RING_SPLIT..N_RINGS, ~4,154..10,054 m, horizon skirt, shadow OFF)
	# Static inner collision faces cover 0..COLLISION_RING_SPLIT (~0..436 m, enclosing Starship pad);
	# MarsTerrainStreamer seamlessly slides a 160x160 m HeightMapShape3D beyond r > 320 m!
	var near_data := _slice_ring_mesh(verts, normals, uvs, 0, SHADOW_RING_SPLIT, SHADOW_RING_SPLIT)
	var mid_data := _slice_ring_mesh(verts, normals, uvs, SHADOW_RING_SPLIT, MID_RING_SPLIT, COLLISION_RING_SPLIT)
	var far_data := _slice_ring_mesh(verts, normals, uvs, MID_RING_SPLIT, N_RINGS, MID_RING_SPLIT)

	var near_mi := MeshInstance3D.new()
	near_mi.name = "TerrainNear"
	near_mi.mesh = near_data["mesh"]
	near_mi.material_override = regolith_mat
	# Flat/rolling near plains receive crisp shadows from habs/rover/Starship/rocks; shadow OFF kills CSM self-shadow acne & saves 4x CSM passes!
	near_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(near_mi)

	var mid_mi := MeshInstance3D.new()
	mid_mi.name = "TerrainMid"
	mid_mi.mesh = mid_data["mesh"]
	mid_mi.material_override = regolith_mat
	mid_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mid_mi)

	var far_mi := MeshInstance3D.new()
	far_mi.name = "TerrainFar"
	far_mi.mesh = far_data["mesh"]
	far_mi.material_override = regolith_mat
	far_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(far_mi)

	# Walkable static inner physics collision covering the entire outpost + ROSA + FSP + Starship pad (~436 m)
	var all_col_faces := PackedVector3Array()
	all_col_faces.append_array(near_data["faces"])
	all_col_faces.append_array(mid_data["faces"])
	var col_body := StaticBody3D.new()
	col_body.name = "TerrainCollisionNear"
	col_body.collision_layer = 1
	col_body.collision_mask = 0
	var col_shape_node := CollisionShape3D.new()
	var concave := ConcavePolygonShape3D.new()
	concave.set_faces(all_col_faces)
	col_shape_node.shape = concave
	col_body.add_child(col_shape_node)
	root.add_child(col_body)

	# Precompute monotonically increasing unwrapped polar ray angles [0..TAU) for O(log N) lookup
	var ray_ang0 := atan2(ray_dirs[0].y, ray_dirs[0].x)
	var ray_angles := PackedFloat32Array()
	ray_angles.resize(N_ANG)
	for k in range(N_ANG):
		ray_angles[k] = fposmod(atan2(ray_dirs[k].y, ray_dirs[k].x) - ray_ang0, TAU)
	ray_angles[0] = 0.0

	var polar_grid := {
		"ring_dists": ring_dists,
		"ray_ang0": ray_ang0,
		"ray_angles": ray_angles,
		"all_verts": verts,
		"mid_mi": mid_mi,
		"mid_verts": mid_data["verts"],
		"mid_normals": mid_data["normals"],
		"mid_uvs": mid_data["uvs"],
		"mid_indices": mid_data["indices"],
		"far_mi": far_mi,
		"far_verts": far_data["verts"],
		"far_normals": far_data["normals"],
		"far_uvs": far_data["uvs"],
		"far_indices": far_data["indices"],
	}

	return {
		"near_mesh": near_mi,
		"mid_mesh": mid_mi,
		"far_mesh": far_mi,
		"collision_body": col_body,
		"polar_grid": polar_grid,
	}


static func _slice_ring_mesh(
	all_verts: PackedVector3Array,
	all_normals: PackedVector3Array,
	all_uvs: PackedVector2Array,
	r_start: int,
	r_end: int,
	col_end_ring: int
) -> Dictionary:
	var ring_count := r_end - r_start
	var v_count := (ring_count + 1) * N_ANG
	var sub_verts := PackedVector3Array()
	var sub_normals := PackedVector3Array()
	var sub_uvs := PackedVector2Array()
	sub_verts.resize(v_count)
	sub_normals.resize(v_count)
	sub_uvs.resize(v_count)

	for i in range(ring_count + 1):
		var src_off := (r_start + i) * N_ANG
		var dst_off := i * N_ANG
		for k in range(N_ANG):
			sub_verts[dst_off + k] = all_verts[src_off + k]
			sub_normals[dst_off + k] = all_normals[src_off + k]
			sub_uvs[dst_off + k] = all_uvs[src_off + k]

	var tri_count := ring_count * N_ANG * 2
	var indices := PackedInt32Array()
	indices.resize(tri_count * 3)

	var col_rings := clampi(col_end_ring - r_start, 0, ring_count)
	var faces := PackedVector3Array()
	if col_rings > 0:
		faces.resize(col_rings * N_ANG * 2 * 3)

	var ptr := 0
	for i in range(ring_count):
		var row0 := i * N_ANG
		var row1 := (i + 1) * N_ANG
		var emit_col := i < col_rings
		for k in range(N_ANG):
			var k1 := (k + 1) % N_ANG
			var i00 := row0 + k
			var i10 := row1 + k
			var i11 := row1 + k1
			var i01 := row0 + k1

			indices[ptr] = i00
			indices[ptr + 1] = i10
			indices[ptr + 2] = i11
			indices[ptr + 3] = i00
			indices[ptr + 4] = i11
			indices[ptr + 5] = i01

			if emit_col:
				var p00 := sub_verts[i00]
				var p10 := sub_verts[i10]
				var p11 := sub_verts[i11]
				var p01 := sub_verts[i01]
				faces[ptr] = p00
				faces[ptr + 1] = p10
				faces[ptr + 2] = p11
				faces[ptr + 3] = p00
				faces[ptr + 4] = p11
				faces[ptr + 5] = p01
			ptr += 6

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = sub_verts
	arrays[Mesh.ARRAY_NORMAL] = sub_normals
	arrays[Mesh.ARRAY_TEX_UV] = sub_uvs
	arrays[Mesh.ARRAY_INDEX] = indices

	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return {
		"mesh": mesh,
		"faces": faces,
		"verts": sub_verts,
		"normals": sub_normals,
		"uvs": sub_uvs,
		"indices": indices,
	}


# ---------------------------------------------------------------------------
# 3. INSTANCED PROCEDURAL FRACTURED BASALT ROCKS, BOULDERS & COBBLE FIELDS
# ---------------------------------------------------------------------------

static func _is_rock_excluded(x: float, z: float, margin: float) -> bool:
	# 1. Strict exclusion across graded outpost pad (Block 1 H1-H3, North Street, Block 2 H4-H6,
	#    EVA airlock ramps, buried tunnels, and West Roof Casting Apron)
	if x >= PAD_X_MIN - margin and x <= PAD_X_MAX + margin and z >= PAD_Z_MIN - margin and z <= PAD_Z_MAX + margin:
		return true
	# 1B. Explicit exclusion guard for Block 2 (H4-H6) oversized thermal-liner pits + South airlock ramps (x in [-44..+44], z in [18..38])
	if x >= -44.0 - margin and x <= 44.0 + margin and z >= 18.0 - margin and z <= 38.0 + margin:
		return true
	# 1C. Expanded conflict-free West Yard, Dual-Bench Quarry, Topsoil Stockpile, ISRU-ICE-01 Permafrost Processor,
	#     Cold Surge Pad, Dry Tailings Pad, Hardware Staging Pad, and West Arterial (D-035)
	if x >= -126.0 - margin and x <= -32.0 + margin and z >= 16.0 - margin and z <= 82.0 + margin:
		return true
	# 1D. Rotated E-W Charging Rail & ISRU-ICE-01 Meltwater Surge Bladders (D-035)
	if x >= -92.0 - margin and x <= -46.0 + margin and z >= 9.5 - margin and z <= 17.0 + margin:
		return true
	# 2. North EVA rover & exit corridor directly north of Block 2 (H4-H6) apron
	if absf(x) < 28.0 + margin * 0.5 and z > PAD_Z_MAX and z < PAD_Z_MAX + 22.0 + margin:
		return true
	# 3. East Solar Farm flat terrace reserve (ROSA arrays)
	if x > 62.0 - margin and x < 126.0 + margin and z > -20.0 - margin and z < 28.0 + margin:
		return true
	# 4. West Reactor & ISRU drill pad + FSP berm reserve
	if x > -162.0 - margin and x < -64.0 + margin and z > -42.0 - margin and z < 24.0 + margin:
		return true
	# 5. Starship Landing Pads 1 (+180, +300) & 2 (+360, +300) + Olympus aprons (r <= 48 m rock-free)
	var sp_dx := x - STARSHIP_PAD_CX
	var sp_dz := z - STARSHIP_PAD_CZ
	var sp_excl := STARSHIP_ROCK_EXCLUSION_RADIUS + margin + 0.05
	if sp_dx * sp_dx + sp_dz * sp_dz <= sp_excl * sp_excl:
		return true
	var sp2_dx := x - STARSHIP_PAD2_CX
	var sp2_dz := z - STARSHIP_PAD2_CZ
	if sp2_dx * sp2_dx + sp2_dz * sp2_dz <= sp_excl * sp_excl:
		return true
	# 5B. Pad-Side Sabatier ISRU Depot (+100, +310), 3x ISRU Rodwells, NW Precursor Hulks & 4.60 ha Solar Carpet
	var sab_dx := x - 100.0
	var sab_dz := z - 310.0
	var sab_r := 24.0 + margin
	if sab_dx * sab_dx + sab_dz * sab_dz <= sab_r * sab_r:
		return true
	for rod_c: Vector2 in [Vector2(50.0, 340.0), Vector2(50.0, 385.0), Vector2(95.0, 385.0)]:
		var rdx := x - rod_c.x
		var rdz := z - rod_c.y
		var rr := 8.0 + margin
		if rdx * rdx + rdz * rdz <= rr * rr:
			return true
	for hulk_c: Vector2 in [Vector2(-210.0, 290.0), Vector2(-275.0, 315.0), Vector2(-340.0, 295.0)]:
		var hdx := x - hulk_c.x
		var hdz := z - hulk_c.y
		var hr := 18.0 + margin
		if hdx * hdx + hdz * hdz <= hr * hr:
			return true
	if x >= 124.0 - margin and x <= 366.0 + margin and z >= 402.0 - margin and z <= 616.0 + margin:
		return true
	# 6. 10 m-wide rock-free rover haul corridor from North outpost pad (50, 28) to Starship entry (160, 268)
	var ab := ROVER_HAUL_END - ROVER_HAUL_START
	var ab_len_sq := ab.length_squared()
	var ap_x := x - ROVER_HAUL_START.x
	var ap_z := z - ROVER_HAUL_START.y
	var seg_t := clampf((ap_x * ab.x + ap_z * ab.y) / ab_len_sq, 0.0, 1.0)
	var cx := ROVER_HAUL_START.x + ab.x * seg_t
	var cz := ROVER_HAUL_START.y + ab.y * seg_t
	var corr_r := ROVER_HAUL_HALF_WIDTH + margin * 0.5
	var cdx := x - cx
	var cdz := z - cz
	if cdx * cdx + cdz * cdz <= corr_r * corr_r:
		return true
	return false


static func _make_basalt_rock_material() -> StandardMaterial3D:
	# Fast 64x64 procedural vesicular Martian basalt albedo + bump->normal texture
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for iy in range(sz):
		for ix in range(sz):
			var u := float(ix) / float(sz)
			var v := float(iy) / float(sz)
			var ang_x := u * TAU
			var ang_y := v * TAU
			var n1 := 0.5 + 0.25 * sin(ang_x * 2.0 + sin(ang_y * 3.0)) + 0.25 * cos(ang_y * 2.0 - cos(ang_x * 3.0))
			var n2 := _hash21(float(ix) * 0.73 + 1.3, float(iy) * 0.73 + 7.9)
			var pit := 0.74 if n2 > 0.87 else 1.0
			var lum := clampf((0.80 + 0.16 * n1 + 0.08 * n2) * pit, 0.55, 1.0)
			alb.set_pixel(ix, iy, Color(lum, lum * 0.96, lum * 0.93, 1.0))
			var bh := clampf(0.32 + 0.42 * n1 + 0.26 * n2 - (0.30 if n2 > 0.87 else 0.0), 0.0, 1.0)
			bmp.set_pixel(ix, iy, Color(bh, bh, bh, 1.0))
	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(2.8)
	bmp.generate_mipmaps()

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.54, 0.43, 0.36)
	mat.albedo_texture = ImageTexture.create_from_image(alb)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bmp)
	mat.normal_scale = 0.62
	mat.uv1_triplanar = true
	mat.uv1_triplanar_sharpness = 3.5
	mat.uv1_scale = Vector3(2.4, 2.4, 2.4)
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.85
	mat.metallic = 0.0
	mat.metallic_specular = 0.28
	return mat


static func _make_basalt_rock_meshes() -> Array[ArrayMesh]:
	return [
		_generate_fractured_basalt_mesh(104729, Vector3(1.18, 0.64, 0.96), 7), # slabby tabular cobble
		_generate_fractured_basalt_mesh(224737, Vector3(1.06, 0.86, 0.92), 8), # blocky angular boulder
		_generate_fractured_basalt_mesh(350377, Vector3(1.32, 0.78, 1.05), 9), # dramatic ventifact outcrop
	]


static func _generate_fractured_basalt_mesh(seed_val: int, stretch: Vector3, plane_count: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var phi := (1.0 + sqrt(5.0)) * 0.5
	var base_verts: Array[Vector3] = [
		Vector3(-1, phi, 0).normalized(), Vector3(1, phi, 0).normalized(),
		Vector3(-1, -phi, 0).normalized(), Vector3(1, -phi, 0).normalized(),
		Vector3(0, -1, phi).normalized(), Vector3(0, 1, phi).normalized(),
		Vector3(0, -1, -phi).normalized(), Vector3(0, 1, -phi).normalized(),
		Vector3(phi, 0, -1).normalized(), Vector3(phi, 0, 1).normalized(),
		Vector3(-phi, 0, -1).normalized(), Vector3(-phi, 0, 1).normalized(),
	]
	var tris: Array[Vector3i] = [
		Vector3i(0, 11, 5), Vector3i(0, 5, 1), Vector3i(0, 1, 7), Vector3i(0, 7, 10), Vector3i(0, 10, 11),
		Vector3i(1, 5, 9), Vector3i(5, 11, 4), Vector3i(11, 10, 2), Vector3i(10, 7, 6), Vector3i(7, 1, 8),
		Vector3i(3, 9, 4), Vector3i(3, 4, 2), Vector3i(3, 2, 6), Vector3i(3, 6, 8), Vector3i(3, 8, 9),
		Vector3i(4, 9, 5), Vector3i(2, 4, 11), Vector3i(6, 2, 10), Vector3i(8, 6, 7), Vector3i(9, 8, 1),
	]

	var mid_cache: Dictionary = {}
	var new_tris: Array[Vector3i] = []
	for t: Vector3i in tris:
		var a := t.x
		var b := t.y
		var c := t.z
		var ab := _ico_midpoint(base_verts, mid_cache, a, b)
		var bc := _ico_midpoint(base_verts, mid_cache, b, c)
		var ca := _ico_midpoint(base_verts, mid_cache, c, a)
		new_tris.append(Vector3i(a, ab, ca))
		new_tris.append(Vector3i(b, bc, ab))
		new_tris.append(Vector3i(c, ca, bc))
		new_tris.append(Vector3i(ab, bc, ca))
	tris = new_tris

	var planes: Array = []
	for _pi in range(plane_count):
		var n := Vector3(rng.randf_range(-1.0, 1.0), rng.randf_range(-0.85, 1.0), rng.randf_range(-1.0, 1.0))
		if n.length_squared() < 0.01:
			n = Vector3.UP
		n = n.normalized()
		var dist := rng.randf_range(0.56, 0.78)
		planes.append([n, dist])
	planes.append([Vector3(0.0, -1.0, 0.0), 0.52])

	var min_y := INF
	var max_y := -INF
	for i in range(base_verts.size()):
		var v := base_verts[i]
		for pl: Array in planes:
			var pn: Vector3 = pl[0]
			var pd: float = pl[1]
			var d := v.dot(pn)
			if d > pd:
				v -= pn * (d - pd) * 0.90
		var jitter := 1.0 + rng.randf_range(-0.045, 0.045)
		v = Vector3(v.x * stretch.x, v.y * stretch.y, v.z * stretch.z) * jitter
		base_verts[i] = v
		min_y = minf(min_y, v.y)
		max_y = maxf(max_y, v.y)

	var y_shift := lerpf(min_y, max_y, 0.28)
	for i in range(base_verts.size()):
		base_verts[i].y -= y_shift

	var out_verts := PackedVector3Array()
	var out_normals := PackedVector3Array()
	var out_colors := PackedColorArray()
	out_verts.resize(tris.size() * 3)
	out_normals.resize(tris.size() * 3)
	out_colors.resize(tris.size() * 3)

	var vi := 0
	for t: Vector3i in tris:
		var p0 := base_verts[t.x]
		var p1 := base_verts[t.y]
		var p2 := base_verts[t.z]
		var center := (p0 + p1 + p2) * (1.0 / 3.0)
		var fn := (p2 - p0).cross(p1 - p0)
		if fn.dot(center) < 0.0:
			var tmp := p1
			p1 = p2
			p2 = tmp
			fn = -fn
		fn = fn.normalized() if fn.length_squared() > 1e-10 else Vector3.UP

		var top_dust := _smoothstep(0.28, 0.85, fn.y)
		var col := Color(0.64, 0.61, 0.60).lerp(Color(1.0, 0.83, 0.70), top_dust)

		out_verts[vi] = p0
		out_verts[vi + 1] = p1
		out_verts[vi + 2] = p2
		out_normals[vi] = fn
		out_normals[vi + 1] = fn
		out_normals[vi + 2] = fn
		out_colors[vi] = col
		out_colors[vi + 1] = col
		out_colors[vi + 2] = col
		vi += 3

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = out_verts
	arrays[Mesh.ARRAY_NORMAL] = out_normals
	arrays[Mesh.ARRAY_COLOR] = out_colors

	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func _ico_midpoint(verts: Array[Vector3], cache: Dictionary, a: int, b: int) -> int:
	var lo := mini(a, b)
	var hi := maxi(a, b)
	var key := (lo << 16) | hi
	if cache.has(key):
		return int(cache[key])
	var mid := (verts[a] + verts[b]).normalized()
	var idx := verts.size()
	verts.append(mid)
	cache[key] = idx
	return idx


static func _build_basalt_rock_fields(root: Node3D, rock_assets: Array[Dictionary]) -> Node3D:
	var rocks_root := Node3D.new()
	rocks_root.name = "BasaltRockFields"
	root.add_child(rocks_root)

	var rng := RandomNumberGenerator.new()
	rng.seed = 4207183

	# 6 lean MultiMeshInstance3D draw calls across all 6 Blender sculpted archetypes:
	# - Tier 1 (Near-Boot Perseverance Cobble Clusters): Rock_CobbleCluster_06 (index 5), shadow OFF
	# - Tier 2 (Near Shadow-Casting Angular Boulders & Ventifacts): indices 0, 1, 2 (r <= 145 m)
	# - Tier 3 (Mid/Outer Slabs & Pitted Volcanic Outcrops): indices 3, 4 (shadow OFF past CSM)
	_scatter_rock_tier(rocks_root, "NearCobbleClusters", rock_assets[5], rng, 840, 26.0, 138.0, 0.44, 1.08, 1.5, false, 115.0)
	_scatter_rock_tier(rocks_root, "NearAngularRocksA", rock_assets[0], rng, 280, 28.0, 145.0, 0.16, 0.56, 2.5, true, 185.0)
	_scatter_rock_tier(rocks_root, "NearAngularRocksB", rock_assets[1], rng, 240, 32.0, 145.0, 0.22, 0.72, 3.0, true, 210.0)
	_scatter_rock_tier(rocks_root, "NearVentifacts", rock_assets[2], rng, 145, 36.0, 145.0, 0.36, 1.05, 3.8, true, 280.0)
	_scatter_rock_tier(rocks_root, "MidBasaltSlabs", rock_assets[3], rng, 190, 90.0, 325.0, 0.48, 1.48, 4.5, false, 380.0)
	_scatter_rock_tier(rocks_root, "OuterPittedOutcrops", rock_assets[4], rng, 135, 110.0, 360.0, 0.65, 1.85, 6.0, false, 480.0)

	return rocks_root


static func _scatter_rock_tier(
	parent: Node3D,
	tier_name: String,
	rock_asset: Dictionary,
	rng: RandomNumberGenerator,
	target_count: int,
	min_r: float,
	max_r: float,
	min_scale: float,
	max_scale: float,
	excl_margin: float,
	cast_shadows: bool,
	vis_range_end: float
) -> MultiMeshInstance3D:
	var mesh: Mesh = rock_asset["mesh"]
	var mat: Material = rock_asset["material"]
	var mesh_half_h: float = float(rock_asset.get("half_h", 0.55))
	var mesh_rad: float = float(rock_asset.get("radius", 0.80))

	var transforms: Array[Transform3D] = []
	var colors: Array[Color] = []
	transforms.resize(target_count)
	colors.resize(target_count)

	var placed := 0
	var attempts := 0
	var max_attempts := target_count * 12

	while placed < target_count and attempts < max_attempts:
		attempts += 1
		var ang := rng.randf() * TAU
		var u := pow(rng.randf(), 0.74)
		var rad := lerpf(min_r, max_r, u)
		var x := cos(ang) * rad
		var z := sin(ang) * rad

		if _is_rock_excluded(x, z, excl_margin):
			continue

		var cluster := _vnoise(x * 0.032 + 11.4, z * 0.032 - 6.8)
		if rng.randf() > 0.24 + 0.76 * cluster:
			continue

		var y := sample_terrain_height(x, z)
		var n := sample_terrain_normal(x, z, 0.75)

		var sc_base := lerpf(min_scale, max_scale, pow(rng.randf(), 1.65))
		var sc := Vector3(
			sc_base * rng.randf_range(0.84, 1.22),
			sc_base * rng.randf_range(0.76, 1.14),
			sc_base * rng.randf_range(0.84, 1.22)
		)
		var yaw := rng.randf() * TAU
		var tilt_x := rng.randf_range(-0.14, 0.14)
		var tilt_z := rng.randf_range(-0.14, 0.14)
		var up_vec := n.lerp(Vector3.UP, 0.50).normalized()
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var right := up_vec.cross(fwd).normalized()
		fwd = right.cross(up_vec).normalized()
		var basis := Basis(right, up_vec, fwd)
		basis = basis.rotated(right, tilt_x).rotated(fwd, tilt_z).scaled(sc)

		# True tangent-slope burial using actual GLB mesh dimensions
		var slope_tan := sqrt(maxf(1.0 - n.y * n.y, 0.0)) / maxf(n.y, 0.25)
		var rock_half_h := sc.y * mesh_half_h
		var rock_rad := maxf(sc.x, sc.z) * mesh_rad
		var slope_sink := rock_half_h * 0.18 + slope_tan * rock_rad * 0.78
		var pos := Vector3(x, y - slope_sink, z)

		var tint_t := rng.randf()
		var c_dark := Color(0.42, 0.40, 0.39)
		var c_rust := Color(0.92, 0.74, 0.62)
		var inst_col := c_dark.lerp(c_rust, tint_t * 0.85) * rng.randf_range(0.86, 1.08)

		transforms[placed] = Transform3D(basis, pos)
		colors[placed] = inst_col
		placed += 1

	return _make_rock_multimesh(parent, tier_name, mesh, mat, transforms.slice(0, placed), colors.slice(0, placed), cast_shadows, vis_range_end)


static func _make_rock_multimesh(
	parent: Node3D,
	tier_name: String,
	mesh: Mesh,
	mat: Material,
	transforms: Array[Transform3D],
	colors: Array[Color],
	cast_shadows: bool,
	vis_range_end: float
) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
		mm.set_instance_color(i, colors[i])

	var mmi := MultiMeshInstance3D.new()
	mmi.name = tier_name
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = (
		GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if cast_shadows
		else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	)
	mmi.visibility_range_end = vis_range_end
	mmi.visibility_range_end_margin = vis_range_end * 0.14
	mmi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	parent.add_child(mmi)
	return mmi


## Builds ultra-subtle ground-hugging Martian saltation dust veils (GPUParticles3D, 1 draw call):
## wide horizontal sunlit haze ribbons (alpha <= 0.028, zero visible circular blobs/wisps)
## skimming ankle height (0.04..0.45 m) and auto-suppressed indoors, underground & high orbit.
static func _build_wind_dust_particles(root: Node3D) -> GPUParticles3D:
	if _dust_puff_tex == null:
		var w := 128
		var h := 32
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		for iy in range(h):
			var v := (float(iy) + 0.5) / float(h) * 2.0 - 1.0
			# Ultra-soft vertical Gaussian veil hugging the ground (zero sharp quad edge)
			var vy := exp(-v * v * 5.2) * (1.0 - _smoothstep(0.50, 1.0, absf(v)))
			for ix in range(w):
				var u := (float(ix) + 0.5) / float(w) * 2.0 - 1.0
				var hx := exp(-u * u * 2.8) * (1.0 - _smoothstep(0.55, 1.0, absf(u)))
				var streak := 0.80 + 0.20 * _vnoise(float(ix) * 0.08 + 3.1, float(iy) * 0.28 + 7.4)
				var a := clampf(hx * vy * streak, 0.0, 1.0)
				img.set_pixel(ix, iy, Color(1.0, 1.0, 1.0, a))
		img.generate_mipmaps()
		_dust_puff_tex = ImageTexture.create_from_image(img)

	var pmat := ParticleProcessMaterial.new()
	pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pmat.emission_box_extents = Vector3(24.0, 0.14, 24.0)
	pmat.direction = Vector3(0.95, 0.008, -0.30) # prevailing WSW -> ENE gentle Martian gust
	pmat.spread = 8.0
	pmat.initial_velocity_min = 1.4 # slow, authentic 6-8 mbar Mars intermittent gust speed (NOT fast/constant!)
	pmat.initial_velocity_max = 2.6
	pmat.gravity = Vector3(0.0, -0.015, 0.0)
	pmat.scale_min = 0.85
	pmat.scale_max = 1.35
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.32, 0.68, 1.0])
	grad.colors = PackedColorArray([
		Color(0.84, 0.57, 0.38, 0.0),
		Color(0.84, 0.57, 0.38, 0.020), # whisper-faint sunlit dust veil during intermittent gusts only
		Color(0.82, 0.55, 0.37, 0.017),
		Color(0.80, 0.52, 0.35, 0.0),
	])
	var gtex := GradientTexture1D.new()
	gtex.gradient = grad
	pmat.color_ramp = gtex

	var qmat := StandardMaterial3D.new()
	qmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	qmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	qmat.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	qmat.vertex_color_use_as_albedo = true
	qmat.albedo_texture = _dust_puff_tex
	qmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	qmat.no_depth_test = false
	qmat.roughness = 1.0

	var quad := QuadMesh.new()
	quad.size = Vector2(8.5, 0.50) # wide, low-slung horizontal saltation shimmer sheet
	quad.material = qmat

	var gp := GPUParticles3D.new()
	gp.name = "MarsWindDustParticles"
	gp.amount = 22
	gp.lifetime = 5.4
	gp.preprocess = 0.0 # starts dead calm until an intermittent gust arrives!
	gp.visibility_aabb = AABB(Vector3(-34.0, -3.0, -34.0), Vector3(68.0, 8.0, 68.0))
	gp.process_material = pmat
	gp.draw_pass_1 = quad
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gp.emitting = false
	gp.visible = false
	root.add_child(gp)
	return gp


# ---------------------------------------------------------------------------
# 4. WALK-UNTIL-O2-RUNS-OUT DYNAMIC OUTER COLLIDER & STREAMING FAR ROCKS
# ---------------------------------------------------------------------------

## Returns true when (x, z) lies inside the graded Main Outpost Pad footprint
## (enclosing Block 1 H1-H3 basements & tunnels and Block 2 H4-H6 excavated pits/basements).
static func is_inside_outpost_pad(x: float, z: float) -> bool:
	return x >= PAD_X_MIN and x <= PAD_X_MAX and z >= PAD_Z_MIN and z <= PAD_Z_MAX


## Returns true if the square patch [cx - half_span .. cx + half_span] x [cz - half_span .. cz + half_span]
## overlaps ANY graded or blended zone modified in sample_terrain_height().
## Keeps fill_heightmap_patch()'s pure-HiRISE fast path 100% mathematically identical to sample_terrain_height().
static func _patch_overlaps_graded_zones(cx: float, cz: float, half_span: float) -> bool:
	var x0 := cx - half_span
	var x1 := cx + half_span
	var z0 := cz - half_span
	var z1 := cz + half_span
	# 1. Main Outpost Pad + 36 m C1 blend (+4 m safety margin)
	if x1 >= PAD_X_MIN - 40.0 and x0 <= PAD_X_MAX + 40.0 and z1 >= PAD_Z_MIN - 40.0 and z0 <= PAD_Z_MAX + 40.0:
		return true
	# 2. East Solar Farm Terrace (ROSA: x in [48..142], z in [-40..46])
	if x1 >= 44.0 and x0 <= 146.0 and z1 >= -44.0 and z0 <= 50.0:
		return true
	# 3. Starship Landing Pad 1 (180, 300) + 62 m blend (+4 m margin)
	var sp_r := STARSHIP_PAD_BLEND_RADIUS + 4.0
	if x1 >= STARSHIP_PAD_CX - sp_r and x0 <= STARSHIP_PAD_CX + sp_r and z1 >= STARSHIP_PAD_CZ - sp_r and z0 <= STARSHIP_PAD_CZ + sp_r:
		return true
	# 4. Starship Landing Pad 2 (360, 300) + 62 m blend (+4 m margin)
	if x1 >= STARSHIP_PAD2_CX - sp_r and x0 <= STARSHIP_PAD2_CX + sp_r and z1 >= STARSHIP_PAD2_CZ - sp_r and z0 <= STARSHIP_PAD2_CZ + sp_r:
		return true
	# 5. 4.60 ha Solar Propellant Carpet Terrace + 26 m blend (x in [98..392], z in [378..642], +4 m margin)
	if x1 >= 94.0 and x0 <= 396.0 and z1 >= 374.0 and z0 <= 646.0:
		return true
	return false


## Bulk-fills a HeightMapShape3D buffer (scaled by 1/cell_size for uniform CollisionShape3D scale)
## with zero per-vertex Callable overhead so dynamic outer collider rebuilds stay under a 144Hz frame!
static func fill_heightmap_patch(
	buf: PackedFloat32Array,
	grid: int,
	cx: float,
	cz: float,
	cell_size: float
) -> void:
	if not _dtm_loaded:
		_ensure_nasa_dtm_loaded()
	var half_span := float(grid - 1) * 0.5 * cell_size
	var x0 := cx - half_span
	var z0 := cz - half_span
	var inv_scale := 1.0 / cell_size

	# Ultra-fast inlined path ONLY for pure unmodified NASA HiRISE interior
	# (strictly disjoint from ALL graded pads, terraces, solar carpet & blend skirts!)
	var max_abs := maxf(absf(cx) + half_span, absf(cz) + half_span)
	if _dtm_available and not _patch_overlaps_graded_zones(cx, cz, half_span) and max_abs <= _dtm_half_size - 176.0:
		var raw := _dtm_raw_rgb
		var w := _dtm_w
		var h := _dtm_h
		var wf := float(w)
		var hf := float(h)
		var max_x := w - 1
		var max_y := h - 1
		var inv_w := _dtm_inv_world
		var min_e := _dtm_min_elev
		var e_scale := _dtm_elev_scale
		var idx := 0
		for iz in range(grid):
			var wz := z0 + float(iz) * cell_size
			var fy := clampf((wz * inv_w + 0.5) * hf - 0.5, 0.0, float(max_y))
			var iy0 := int(fy)
			var iy1 := mini(iy0 + 1, max_y)
			var ty := fy - float(iy0)
			var row0 := iy0 * w
			var row1 := iy1 * w
			for ix in range(grid):
				var wx := x0 + float(ix) * cell_size
				var fx := clampf((wx * inv_w + 0.5) * wf - 0.5, 0.0, float(max_x))
				var ix0 := int(fx)
				var ix1 := mini(ix0 + 1, max_x)
				var tx := fx - float(ix0)
				var o00 := (row0 + ix0) * 3
				var o10 := (row0 + ix1) * 3
				var o01 := (row1 + ix0) * 3
				var o11 := (row1 + ix1) * 3
				var h00 := float((raw[o00] << 8) | raw[o00 + 1])
				var h10 := float((raw[o10] << 8) | raw[o10 + 1])
				var h01 := float((raw[o01] << 8) | raw[o01 + 1])
				var h11 := float((raw[o11] << 8) | raw[o11 + 1])
				var hx0 := h00 + (h10 - h00) * tx
				var hx1 := h01 + (h11 - h01) * tx
				buf[idx] = (min_e + (hx0 + (hx1 - hx0) * ty) * e_scale) * inv_scale
				idx += 1
		return

	# General exact path (covers pad blends, Starship apron, and >4 km outer continuation)
	var idx2 := 0
	for iz in range(grid):
		var wz := z0 + float(iz) * cell_size
		for ix in range(grid):
			var wx := x0 + float(ix) * cell_size
			buf[idx2] = sample_terrain_height(wx, wz) * inv_scale
			idx2 += 1


class MarsTerrainStreamer extends Node3D:
	## Walk-until-O2-runs-out 2-tier sliding visual clipmap & fixed-slot immutable rock pool:
	##  1. Sliding 256 m x 256 m (65 x 65 @ 4.0 m = native HiRISE resolution!) HeightMapShape3D
	##     physics collider + matching 1-draw-call ClipmapInner (StreamingTerrainPatch, r > 380 m)
	##     AND 1,024 m x 1,024 m (129 x 129 @ 8.0 m, inner +-128 m hole stitched 1:1!) ClipmapMid
	##     (StreamingTerrainMidPatch, r > 720 m) covering the ENTIRE 450 m Arcadia Bullseye Ice Crater
	##     in crisp 8 m 3D geometry with zero seams and zero coarse 45 m polygon facets!
	##  2. Unified Fixed Per-Cell Slot-Slice Rock Allocator across ALL 6 sculpted 2048^2 Blender meshes
	##     (ONLY 6 MultiMeshInstance3D draw calls total across 0 m..10 km, physics_interpolation OFF!):
	##     each 48 m x 48 m world cell owns an immutable slice [slot_id*CAP .. +CAP-1] for its entire
	##     lifetime while in range -> ZERO re-indexing, ZERO teleporting, ZERO shuffling mathematically!
	const PATCH_GRID: int = 65 # 65 x 65 verts = 64 x 64 cells (8,192 tris, 1 draw call)
	const CELL_SIZE: float = 4.0 # 256 m x 256 m inner clipmap (exact 4.0 m/px NASA HiRISE!)
	const HALF_SPAN: float = float(PATCH_GRID - 1) * 0.5 * CELL_SIZE # 128.0 m
	const PURE_CORE_HALF: float = 104.0 # 100% pure sample_terrain_height when ClipmapInner is solo
	const CULL_QUAD_HALF: float = 120.0 # solo polar hole cull half-extent

	# Ring 1: 896 m x 896 m @ 8.0 m nested visual clipmap (encloses full 450 m Bullseye Crater + opposite rim!)
	const MID_GRID: int = 113 # 113 x 113 verts (23,040 tris outside inner +-128 m hole, 1 draw call)
	const MID_CELL_SIZE: float = 8.0 # exact 2x multiple of CELL_SIZE -> water-tight T-junction-free stitch!
	const MID_HALF_SPAN: float = float(MID_GRID - 1) * 0.5 * MID_CELL_SIZE # 448.0 m
	const MID_PURE_CORE_HALF: float = 416.0 # 832 m x 832 m pure exact HiRISE 8 m geometry!
	const MID_CULL_QUAD_HALF: float = 440.0 # cull coarse TerrainMid/Far quads inside +-440 m
	const MID_HOLE_MIN: int = 40 # (40 - 56) * 8.0 = -128.0 m (exact match to ClipmapInner!)
	const MID_HOLE_MAX: int = 72 # (72 - 56) * 8.0 = +128.0 m

	const ACTIVATE_RADIUS: float = 320.0 # physics overlaps static inner collision (436 m) by 116 m
	const DEACTIVATE_RADIUS: float = 295.0
	const VISUAL_ACTIVATE_RADIUS: float = 380.0 # Ring 0 (ClipmapInner) clears TerrainNear (~206 m)
	const VISUAL_DEACTIVATE_RADIUS: float = 355.0
	const MID_ACTIVATE_RADIUS: float = 660.0 # Ring 1 (ClipmapMid +-448 m) clears TerrainNear (660-448=212 m)
	const MID_DEACTIVATE_RADIUS: float = 630.0
	const REBUILD_THRESHOLD: float = 24.0 # snapped to 8.0 m multiples -> 128 - 24 = 104 m core!

	# Unified Fixed Per-Cell Slot-Slice Rock Pool (0 m..10 km, ZERO teleportation ever!)
	const ROCK_CELL_SIZE: float = 48.0 # fixed 48 m x 48 m world cells
	const ROCK_WINDOW_RADIUS: int = 3 # 7 x 7 cell neighborhood
	const ROCK_ACTIVATE_DIST: float = 148.0 # populate cell when center enters <= 148 m
	const ROCK_EVICT_DIST: float = 166.0 # 18 m hysteresis prevents boundary thrashing
	const MAX_POOL_CELLS: int = 44 # comfortably > max ~36 active cells inside r <= 166 m

	# Mirror polar grid constants (inner classes cannot reference outer consts during --check-only)
	const _N_ANG: int = 192
	const _SHADOW_RING_SPLIT: int = 42
	const _MID_RING_SPLIT: int = 140
	const _N_RINGS: int = 160
	const _PAD_CX: float = -5.0
	const _PAD_CZ: float = 10.0
	const _PAD_HX: float = 59.0

	# Intermittent Mars 6-8 mbar wind gust envelope (~80% eerily dead-calm, brief 6.5-9.5 s gentle gusts every 32-58 s)
	var wind_gust_active: bool = false
	var _wind_gust_timer: float = 26.0
	var _wind_rng: RandomNumberGenerator = RandomNumberGenerator.new()

	var collider_body: StaticBody3D = null
	var collider_shape_node: CollisionShape3D = null
	var height_shape: HeightMapShape3D = null
	var visual_patch_mi: MeshInstance3D = null # Ring 0: ClipmapInner (256 m @ 4 m)
	var visual_mid_patch_mi: MeshInstance3D = null # Ring 1: ClipmapMid (1,024 m @ 8 m)
	var far_rocks_mmi: MultiMeshInstance3D = null # primary MultiMesh alias for API compatibility
	var streaming_rock_mmis: Array[MultiMeshInstance3D] = [] # all 6 unified global MultiMeshes
	var dust_particles: GPUParticles3D = null

	var patch_active: bool = false
	var visual_patch_active: bool = false
	var mid_patch_active: bool = false
	var patch_center_xz: Vector2 = Vector2(1e9, 1e9)
	var visual_patch_center_xz: Vector2 = Vector2(1e9, 1e9)
	var last_collider_rebuild_usec: int = 0
	var last_visual_rebuild_usec: int = 0
	var last_mid_rebuild_usec: int = 0
	var collider_rebuild_count: int = 0
	var last_rock_cell: Vector2i = Vector2i(999999, 999999)
	var rock_rebuild_count: int = 0

	var _regolith_mat: ShaderMaterial = null
	var _rock_assets: Array[Dictionary] = []
	var _rock_shader_mats: Array[ShaderMaterial] = []
	var _slice_caps: Array[int] = [5, 5, 3, 4, 3, 10] # per-cell fixed slice per mesh (total 30/cell)
	var _zero_xform: Transform3D = Transform3D(Basis.from_scale(Vector3.ZERO), Vector3(0.0, -9999.0, 0.0))
	var _last_synced_day_t: float = -1.0
	var _last_synced_twi_t: float = -1.0

	# Ring 0 (ClipmapInner) buffers
	var _height_buf: PackedFloat32Array = PackedFloat32Array()
	var _vis_height_buf: PackedFloat32Array = PackedFloat32Array()
	var _vis_verts: PackedVector3Array = PackedVector3Array()
	var _vis_normals: PackedVector3Array = PackedVector3Array()
	var _vis_uvs: PackedVector2Array = PackedVector2Array()
	var _vis_indices: PackedInt32Array = PackedInt32Array()
	var _vis_mesh: ArrayMesh = null

	# Ring 1 (ClipmapMid 1,024 m @ 8 m) buffers
	var _mid_height_buf: PackedFloat32Array = PackedFloat32Array()
	var _clip_mid_verts: PackedVector3Array = PackedVector3Array()
	var _clip_mid_normals: PackedVector3Array = PackedVector3Array()
	var _clip_mid_uvs: PackedVector2Array = PackedVector2Array()
	var _clip_mid_indices: PackedInt32Array = PackedInt32Array()
	var _clip_mid_mesh: ArrayMesh = null

	var _polar_ring_dists: PackedFloat32Array = PackedFloat32Array()
	var _polar_ray_ang0: float = 0.0
	var _polar_ray_angles: PackedFloat32Array = PackedFloat32Array()
	var _polar_all_verts: PackedVector3Array = PackedVector3Array()
	var _mid_mi: MeshInstance3D = null
	var _mid_verts: PackedVector3Array = PackedVector3Array()
	var _mid_normals: PackedVector3Array = PackedVector3Array()
	var _mid_uvs: PackedVector2Array = PackedVector2Array()
	var _mid_base_indices: PackedInt32Array = PackedInt32Array()
	var _mid_live_indices: PackedInt32Array = PackedInt32Array()
	var _far_mi: MeshInstance3D = null
	var _far_verts: PackedVector3Array = PackedVector3Array()
	var _far_normals: PackedVector3Array = PackedVector3Array()
	var _far_uvs: PackedVector2Array = PackedVector2Array()
	var _far_base_indices: PackedInt32Array = PackedInt32Array()
	var _far_live_indices: PackedInt32Array = PackedInt32Array()
	var _culled_mid_quads: Dictionary = {} # key: (r_idx << 8) | k -> true
	var _culled_far_quads: Dictionary = {}

	# Fixed Per-Cell Slot-Slice Allocator State (ZERO re-indexing ever!)
	var _cell_to_slot: Dictionary = {} # Vector2i -> int (immutable slot_id in 0..MAX_POOL_CELLS-1)
	var _free_slots: Array[int] = []
	var _active_cells: Dictionary = {} # Vector2i -> Array[Dictionary]
	var _slot_write_gen: Array[PackedInt32Array] = [] # exact write-generation counter per (tier, mm_idx)
	var _slot_transforms: Array = [] # CPU mirror of exact Transform3D written to each (tier, mm_idx)

	var _fill_patch_fn: Callable = Callable()
	var _height_fn: Callable = Callable()
	var _normal_fn: Callable = Callable()
	var _excl_fn: Callable = Callable()
	var _ejecta_fn: Callable = Callable()
	var _tracked_player: Node3D = null
	var _search_cooldown: int = 0


	func setup(
		regolith_mat: Material,
		rocks_root: Node3D,
		rock_assets: Array[Dictionary],
		wind_dust_particles: GPUParticles3D,
		polar_grid: Dictionary,
		fill_patch_fn: Callable,
		height_fn: Callable,
		normal_fn: Callable,
		excl_fn: Callable,
		ejecta_fn: Callable
	) -> void:
		_regolith_mat = regolith_mat as ShaderMaterial
		_rock_assets = rock_assets
		dust_particles = wind_dust_particles
		_fill_patch_fn = fill_patch_fn
		_height_fn = height_fn
		_normal_fn = normal_fn
		_excl_fn = excl_fn
		_ejecta_fn = ejecta_fn
		_wind_rng.seed = 904127
		_height_buf.resize(PATCH_GRID * PATCH_GRID)
		_vis_height_buf.resize(PATCH_GRID * PATCH_GRID)
		_mid_height_buf.resize(MID_GRID * MID_GRID)
		# Run physics collider streaming strictly BEFORE WalkPlayer._physics_process() calls move_and_slide()!
		process_physics_priority = -10

		_rock_shader_mats.clear()
		for ra: Dictionary in _rock_assets:
			if ra["material"] is ShaderMaterial:
				_rock_shader_mats.append(ra["material"] as ShaderMaterial)

		# Cache polar grid references for exact coarse-mesh sampling & hole culling
		_polar_ring_dists = polar_grid["ring_dists"]
		_polar_ray_ang0 = float(polar_grid["ray_ang0"])
		_polar_ray_angles = polar_grid["ray_angles"]
		_polar_all_verts = polar_grid["all_verts"]
		_mid_mi = polar_grid["mid_mi"]
		_mid_verts = polar_grid["mid_verts"]
		_mid_normals = polar_grid["mid_normals"]
		_mid_uvs = polar_grid["mid_uvs"]
		_mid_base_indices = polar_grid["mid_indices"]
		_mid_live_indices = _mid_base_indices.duplicate()
		_far_mi = polar_grid["far_mi"]
		_far_verts = polar_grid["far_verts"]
		_far_normals = polar_grid["far_normals"]
		_far_uvs = polar_grid["far_uvs"]
		_far_base_indices = polar_grid["far_indices"]
		_far_live_indices = _far_base_indices.duplicate()

		# 1. Dynamic outer terrain HeightMapShape3D (uniform CELL_SIZE scale + h/CELL_SIZE buffer)
		# Disable physics interpolation so relocating the static heightmap patch NEVER interpolates mid-tick!
		collider_body = StaticBody3D.new()
		collider_body.name = "DynamicOuterTerrainCollider"
		collider_body.collision_layer = 1
		collider_body.collision_mask = 0
		collider_body.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(collider_body)

		height_shape = HeightMapShape3D.new()
		height_shape.map_width = PATCH_GRID
		height_shape.map_depth = PATCH_GRID
		collider_shape_node = CollisionShape3D.new()
		collider_shape_node.shape = height_shape
		collider_shape_node.scale = Vector3(CELL_SIZE, CELL_SIZE, CELL_SIZE)
		collider_shape_node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		collider_shape_node.disabled = true
		collider_body.add_child(collider_shape_node)

		# 2a. Ring 0: ClipmapInner (65 x 65 @ 4.0 m = 256 m x 256 m, 8,192 tris, 1 draw call)
		var v_count := PATCH_GRID * PATCH_GRID
		_vis_verts.resize(v_count)
		_vis_normals.resize(v_count)
		_vis_uvs.resize(v_count)
		var cells := PATCH_GRID - 1
		_vis_indices.resize(cells * cells * 6)
		var ptr := 0
		for iz in range(cells):
			var row0 := iz * PATCH_GRID
			var row1 := (iz + 1) * PATCH_GRID
			for ix in range(cells):
				var i00 := row0 + ix
				var i10 := row0 + ix + 1
				var i01 := row1 + ix
				var i11 := row1 + ix + 1
				_vis_indices[ptr] = i00
				_vis_indices[ptr + 1] = i10
				_vis_indices[ptr + 2] = i11
				_vis_indices[ptr + 3] = i00
				_vis_indices[ptr + 4] = i11
				_vis_indices[ptr + 5] = i01
				ptr += 6
		_vis_mesh = ArrayMesh.new()
		visual_patch_mi = MeshInstance3D.new()
		visual_patch_mi.name = "StreamingTerrainPatch"
		visual_patch_mi.mesh = _vis_mesh
		visual_patch_mi.material_override = regolith_mat
		visual_patch_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		visual_patch_mi.visible = false
		add_child(visual_patch_mi)

		# 2b. Ring 1: ClipmapMid (129 x 129 @ 8.0 m = 1,024 m x 1,024 m, inner +-128 m hole cut out, 30,720 tris, 1 draw call)
		var mv_count := MID_GRID * MID_GRID
		_clip_mid_verts.resize(mv_count)
		_clip_mid_normals.resize(mv_count)
		_clip_mid_uvs.resize(mv_count)
		var m_cells := MID_GRID - 1
		var hole_cells := (MID_HOLE_MAX - MID_HOLE_MIN) * (MID_HOLE_MAX - MID_HOLE_MIN)
		_clip_mid_indices.resize((m_cells * m_cells - hole_cells) * 6)
		var mptr := 0
		for iz in range(m_cells):
			var row0 := iz * MID_GRID
			var row1 := (iz + 1) * MID_GRID
			for ix in range(m_cells):
				# Omit the exact inner +-128 m square occupied by ClipmapInner (zero overlap!)
				if ix >= MID_HOLE_MIN and ix < MID_HOLE_MAX and iz >= MID_HOLE_MIN and iz < MID_HOLE_MAX:
					continue
				var i00 := row0 + ix
				var i10 := row0 + ix + 1
				var i01 := row1 + ix
				var i11 := row1 + ix + 1
				_clip_mid_indices[mptr] = i00
				_clip_mid_indices[mptr + 1] = i10
				_clip_mid_indices[mptr + 2] = i11
				_clip_mid_indices[mptr + 3] = i00
				_clip_mid_indices[mptr + 4] = i11
				_clip_mid_indices[mptr + 5] = i01
				mptr += 6
		_clip_mid_mesh = ArrayMesh.new()
		visual_mid_patch_mi = MeshInstance3D.new()
		visual_mid_patch_mi.name = "StreamingTerrainMidPatch"
		visual_mid_patch_mi.mesh = _clip_mid_mesh
		visual_mid_patch_mi.material_override = regolith_mat
		visual_mid_patch_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		visual_mid_patch_mi.visible = false
		add_child(visual_mid_patch_mi)

		# 3. Unified Fixed Per-Cell Slot-Slice Rock Pool (ONLY 6 MultiMesh draw calls across 0 m..10 km!)
		_free_slots.clear()
		for si in range(MAX_POOL_CELLS - 1, -1, -1):
			_free_slots.append(si)
		_cell_to_slot.clear()
		_active_cells.clear()

		streaming_rock_mmis.clear()
		_slot_write_gen.clear()
		_slot_transforms.clear()
		var tier_names: Array[String] = [
			"RockPool_Angular01",
			"RockPool_Angular02",
			"RockPool_Ventifact03",
			"RockPool_Slab04",
			"RockPool_Pitted05",
			"RockPool_CobbleCluster06",
		]
		# Hero boulder tiers (Ventifact03 & Pitted05) cast crisp directional sun shadows across Arcadia
		# Planitia & Bullseye Crater, while tiny < 10 cm pebble/cobble tiers (Angular01/02, Slab04,
		# CobbleCluster06) skip shadow-cascade passes (~3.2M fewer shadow tris/frame, zero visual loss!).
		var tier_shadows: Array[int] = [
			GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
			GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
			GeometryInstance3D.SHADOW_CASTING_SETTING_ON,
			GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
			GeometryInstance3D.SHADOW_CASTING_SETTING_ON,
			GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
		]
		for ti in range(6):
			var asset_idx := mini(ti, _rock_assets.size() - 1)
			var ra: Dictionary = _rock_assets[asset_idx]
			var total_slots := MAX_POOL_CELLS * _slice_caps[ti]
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.mesh = ra["mesh"]
			mm.instance_count = total_slots
			mm.visible_instance_count = -1 # all slots stay fixed; unused slots use zero-scale transform!
			var gen_arr := PackedInt32Array()
			gen_arr.resize(total_slots)
			var xf_arr: Array[Transform3D] = []
			xf_arr.resize(total_slots)
			for s in range(total_slots):
				mm.set_instance_transform(s, _zero_xform)
				mm.set_instance_color(s, Color.WHITE)
				gen_arr[s] = 0
				xf_arr[s] = _zero_xform
			_slot_write_gen.append(gen_arr)
			_slot_transforms.append(xf_arr)

			var mmi := MultiMeshInstance3D.new()
			mmi.name = tier_names[ti]
			mmi.multimesh = mm
			mmi.material_override = ra["material"]
			mmi.cast_shadow = tier_shadows[ti]
			mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			mmi.visible = true
			rocks_root.add_child(mmi)
			streaming_rock_mmis.append(mmi)

		far_rocks_mmi = streaming_rock_mmis[5]


	func _physics_process(_delta: float) -> void:
		# Keep DynamicOuterTerrainCollider strictly synchronized with WalkPlayer's physics ticks
		# BEFORE WalkPlayer._physics_process() runs move_and_slide() (even at 5x hyperspeed or during orbit-cam!).
		var phys_pos := _resolve_player_position()
		if phys_pos == Vector3.INF:
			phys_pos = _resolve_tracking_position()
		if phys_pos != Vector3.INF:
			_update_physics_collider_for_position(phys_pos, false)


	func _process(delta: float) -> void:
		_sync_rock_atmospheric_uniforms()
		_step_wind_gust_envelope(delta)
		var pos := _resolve_tracking_position()
		if pos != Vector3.INF:
			_update_visual_and_scatter_for_position(pos, false)


	func _step_wind_gust_envelope(delta: float) -> void:
		_wind_gust_timer -= maxf(delta, 0.0)
		if _wind_gust_timer <= 0.0:
			wind_gust_active = not wind_gust_active
			if wind_gust_active:
				_wind_gust_timer = _wind_rng.randf_range(6.5, 9.5) # brief gentle 6.5-9.5 s WSW gust
			else:
				_wind_gust_timer = _wind_rng.randf_range(34.0, 58.0) # ~80-85% eerily still calm!


	func set_wind_gust_active(active: bool) -> void:
		wind_gust_active = active
		_wind_gust_timer = 8.0 if active else 42.0


	func _sync_rock_atmospheric_uniforms() -> void:
		if _regolith_mat == null or _rock_shader_mats.is_empty():
			return
		var dt_raw: Variant = _regolith_mat.get_shader_parameter("day_t")
		var tw_raw: Variant = _regolith_mat.get_shader_parameter("twilight_t")
		var dt_v: float = float(dt_raw) if dt_raw != null else 1.0
		var tw_v: float = float(tw_raw) if tw_raw != null else 0.0
		if absf(dt_v - _last_synced_day_t) < 0.01 and absf(tw_v - _last_synced_twi_t) < 0.01:
			return
		_last_synced_day_t = dt_v
		_last_synced_twi_t = tw_v
		var sdir: Variant = _regolith_mat.get_shader_parameter("sun_direction")
		for sm: ShaderMaterial in _rock_shader_mats:
			sm.set_shader_parameter("day_t", dt_v)
			sm.set_shader_parameter("twilight_t", tw_v)
			if sdir is Vector3:
				sm.set_shader_parameter("sun_direction", sdir)


	func _is_position_indoors_or_underground(world_pos: Vector3, ground_y: float) -> bool:
		if world_pos.y < ground_y - 0.55:
			return true
		if world_pos.y <= 4.5 and world_pos.z >= -6.4 and world_pos.z <= 9.2:
			for hcx: float in [-30.0, 0.0, 30.0]:
				if absf(world_pos.x - hcx) <= 12.2:
					return true
		return false


	func _update_wind_dust_for_position(world_pos: Vector3) -> void:
		if dust_particles == null or not is_instance_valid(dust_particles):
			return
		var gy: float = float(_height_fn.call(world_pos.x, world_pos.z))
		var indoors := _is_position_indoors_or_underground(world_pos, gy)
		var high_alt := (world_pos.y - gy) > 12.0
		var outdoors_ground := not indoors and not high_alt
		if outdoors_ground:
			dust_particles.position = Vector3(world_pos.x, gy + 0.22, world_pos.z)
			if wind_gust_active:
				if not dust_particles.visible:
					dust_particles.visible = true
				if not dust_particles.emitting:
					dust_particles.emitting = true
			else:
				# Gently stop emitting during calm intervals so existing ribbons drift & fade naturally
				if dust_particles.emitting:
					dust_particles.emitting = false
		else:
			if dust_particles.emitting:
				dust_particles.emitting = false
			if dust_particles.visible:
				dust_particles.visible = false


	func _resolve_player_position() -> Vector3:
		if _tracked_player == null or not is_instance_valid(_tracked_player):
			if _search_cooldown <= 0:
				_search_cooldown = 30
				var tree := get_tree()
				if tree != null and tree.root != null:
					var found := tree.root.find_child("WalkPlayer", true, false)
					if found is Node3D:
						_tracked_player = found as Node3D
			else:
				_search_cooldown -= 1
		if _tracked_player != null and is_instance_valid(_tracked_player):
			return _tracked_player.global_position
		return Vector3.INF


	func _resolve_tracking_position() -> Vector3:
		# Track the active viewport Camera3D first so streaming visual clipmap, crater ejecta rocks,
		# and wind-dust wisps always match the player's actual viewpoint (EVA, rover, or cinematic cam).
		var vp := get_viewport()
		if vp != null:
			var cam := vp.get_camera_3d()
			if cam != null and is_instance_valid(cam):
				return cam.global_position
		return _resolve_player_position()


	## Returns a flat array of all currently active deterministic streaming rock records:
	## [{cell: Vector2i, id: int, x: float, y: float, z: float, bottom_y: float, ground_y: float,
	##   downhill_ground_y: float, transform: Transform3D}]
	func get_active_rock_records() -> Array[Dictionary]:
		var out: Array[Dictionary] = []
		var keys := _active_cells.keys()
		keys.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a.x < b.x) if a.x != b.x else (a.y < b.y))
		for k: Vector2i in keys:
			var list: Array = _active_cells[k]
			for rec: Dictionary in list:
				out.append(rec)
		return out


	func _update_physics_collider_for_position(world_pos: Vector3, force: bool = false) -> bool:
		var xz := Vector2(world_pos.x, world_pos.z)
		var r := xz.length()
		var want_phys := r > ACTIVATE_RADIUS or (patch_active and r > DEACTIVATE_RADIUS)
		if want_phys:
			var moved_far := force or not patch_active or xz.distance_to(patch_center_xz) > REBUILD_THRESHOLD
			if moved_far:
				_rebuild_physics_collider_only(xz)
				return true
		elif patch_active:
			patch_active = false
			if collider_shape_node != null:
				collider_shape_node.disabled = true
		return false


	func _update_visual_and_scatter_for_position(world_pos: Vector3, force: bool = false) -> bool:
		var xz := Vector2(world_pos.x, world_pos.z)
		var r := xz.length()
		var rebuilt := false

		# 1. 2-tier visual clipmap (Ring 0 > 380 m, Ring 1 > 660 m)
		var want_vis := r > VISUAL_ACTIVATE_RADIUS or (visual_patch_active and r > VISUAL_DEACTIVATE_RADIUS)
		var want_mid := want_vis and (r > MID_ACTIVATE_RADIUS or (mid_patch_active and r > MID_DEACTIVATE_RADIUS))
		if want_vis:
			var moved_far := force or not visual_patch_active or xz.distance_to(visual_patch_center_xz) > REBUILD_THRESHOLD
			var vis_toggled := (want_vis != visual_patch_active) or (want_mid != mid_patch_active)
			if moved_far or vis_toggled:
				_rebuild_visual_clipmaps(xz, want_mid)
				rebuilt = true
		elif visual_patch_active or mid_patch_active:
			_deactivate_visual_patch()

		# 2. Unified Fixed Per-Cell Slot-Slice Rock Pool (works EVERYWHERE 0 m..10 km -> ZERO seam, ZERO teleporting!)
		if not streaming_rock_mmis.is_empty():
			var cell := Vector2i(int(floorf(xz.x / ROCK_CELL_SIZE)), int(floorf(xz.y / ROCK_CELL_SIZE)))
			if force or cell != last_rock_cell or _active_cells.is_empty():
				_update_rock_grid_window(cell, force)

		# 3. Ultra-subtle ground-hugging Martian saltation dust veils (auto-hidden indoors, underground & high orbit)
		_update_wind_dust_for_position(world_pos)
		return rebuilt


	## Updates the dynamic HeightMapShape3D patch, 2-tier visual clipmap,
	## and unified fixed-slot rock pool for any world position (0 m..10 km).
	func update_for_position(world_pos: Vector3, force: bool = false) -> bool:
		var phys_rebuilt := _update_physics_collider_for_position(world_pos, force)
		var vis_rebuilt := _update_visual_and_scatter_for_position(world_pos, force)
		return phys_rebuilt or vis_rebuilt


	func _deactivate_visual_patch() -> void:
		visual_patch_active = false
		mid_patch_active = false
		visual_patch_center_xz = Vector2(1e9, 1e9)
		if visual_patch_mi != null:
			visual_patch_mi.visible = false
		if visual_mid_patch_mi != null:
			visual_mid_patch_mi.visible = false
		_restore_culled_polar_quads()


	func _rebuild_physics_collider_only(target_xz: Vector2) -> void:
		var t0 := Time.get_ticks_usec()
		# Snap patch center to exact MID_CELL_SIZE (8.0 m = 2 * CELL_SIZE) so physics & visual clipmaps align 1:1 on HiRISE!
		var cx := roundf(target_xz.x / MID_CELL_SIZE) * MID_CELL_SIZE
		var cz := roundf(target_xz.y / MID_CELL_SIZE) * MID_CELL_SIZE
		patch_center_xz = Vector2(cx, cz)
		patch_active = true

		_fill_patch_fn.call(_height_buf, PATCH_GRID, cx, cz, CELL_SIZE)
		collider_body.position = Vector3(cx, 0.0, cz)
		collider_body.reset_physics_interpolation()
		height_shape.map_data = _height_buf
		collider_shape_node.disabled = false
		last_collider_rebuild_usec = Time.get_ticks_usec() - t0
		collider_rebuild_count += 1


	func _rebuild_visual_clipmaps(target_xz: Vector2, enable_mid: bool) -> void:
		var cx := roundf(target_xz.x / MID_CELL_SIZE) * MID_CELL_SIZE
		var cz := roundf(target_xz.y / MID_CELL_SIZE) * MID_CELL_SIZE
		visual_patch_center_xz = Vector2(cx, cz)
		if enable_mid:
			_rebuild_mid_clipmap_patch(cx, cz)
		elif mid_patch_active:
			mid_patch_active = false
			if visual_mid_patch_mi != null:
				visual_mid_patch_mi.visible = false
		_rebuild_visual_patch(cx, cz, enable_mid)


	func _rebuild_mid_clipmap_patch(cx: float, cz: float) -> void:
		var tm0 := Time.get_ticks_usec()
		mid_patch_active = true

		# 1. Cull coarse TerrainMid / TerrainFar quads strictly inside +-504 m of (cx, cz)
		_update_polar_hole_culling(cx, cz, MID_CULL_QUAD_HALF)

		# 2. Bulk-fill 129 x 129 @ 8.0 m (1,024 m x 1,024 m) directly from cached NASA HiRISE DTM
		_fill_patch_fn.call(_mid_height_buf, MID_GRID, cx, cz, MID_CELL_SIZE)

		var x0 := cx - MID_HALF_SPAN
		var z0 := cz - MID_HALF_SPAN
		var idx := 0
		for iz in range(MID_GRID):
			var wz := z0 + float(iz) * MID_CELL_SIZE
			var dz_abs := absf(wz - cz)
			for ix in range(MID_GRID):
				var wx := x0 + float(ix) * MID_CELL_SIZE
				var h_true := _mid_height_buf[idx] * MID_CELL_SIZE
				var edge_d := maxf(absf(wx - cx), dz_abs)
				var py := h_true
				if edge_d > MID_PURE_CORE_HALF:
					var sample := _sample_polar_coarse_height(wx, wz)
					var h_coarse: float = float(sample[0])
					var blend_t := _smoothstep_local(MID_PURE_CORE_HALF, MID_HALF_SPAN - 8.0, edge_d)
					py = lerpf(h_true, h_coarse, blend_t)
				_clip_mid_verts[idx] = Vector3(wx, py, wz)
				_clip_mid_uvs[idx] = Vector2(wx * 0.01, wz * 0.01)
				idx += 1

		# 3. Compute smooth central-difference normals BEFORE outermost 1-ring rim tuck (ZERO dark ribbon seam!)
		for iz in range(MID_GRID):
			var iz_m := maxi(iz - 1, 0)
			var iz_p := mini(iz + 1, MID_GRID - 1)
			var row_m := iz_m * MID_GRID
			var row_c := iz * MID_GRID
			var row_p := iz_p * MID_GRID
			var inv_dz := 1.0 / (float(iz_p - iz_m) * MID_CELL_SIZE)
			for ix in range(MID_GRID):
				var ix_m := maxi(ix - 1, 0)
				var ix_p := mini(ix + 1, MID_GRID - 1)
				var nx := (_clip_mid_verts[row_c + ix_m].y - _clip_mid_verts[row_c + ix_p].y) / (float(ix_p - ix_m) * MID_CELL_SIZE)
				var nz := (_clip_mid_verts[row_m + ix].y - _clip_mid_verts[row_p + ix].y) * inv_dz
				var inv_len := 1.0 / sqrt(nx * nx + 1.0 + nz * nz)
				_clip_mid_normals[row_c + ix] = Vector3(nx * inv_len, inv_len, nz * inv_len)

		# 4. Gently tuck ONLY the outermost 1-ring perimeter (512 m away) downward by 0.16 m to seal any sky crack
		for i in range(MID_GRID):
			_clip_mid_verts[i].y -= 0.16
			_clip_mid_verts[(MID_GRID - 1) * MID_GRID + i].y -= 0.16
			if i > 0 and i < MID_GRID - 1:
				_clip_mid_verts[i * MID_GRID].y -= 0.16
				_clip_mid_verts[i * MID_GRID + (MID_GRID - 1)].y -= 0.16

		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = _clip_mid_verts
		arrays[Mesh.ARRAY_NORMAL] = _clip_mid_normals
		arrays[Mesh.ARRAY_TEX_UV] = _clip_mid_uvs
		arrays[Mesh.ARRAY_INDEX] = _clip_mid_indices

		_clip_mid_mesh.clear_surfaces()
		_clip_mid_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		visual_mid_patch_mi.visible = true
		last_mid_rebuild_usec = Time.get_ticks_usec() - tm0


	func _rebuild_visual_patch(cx: float, cz: float, stitch_to_mid: bool) -> void:
		var tv0 := Time.get_ticks_usec()
		visual_patch_active = true

		# When ClipmapMid is NOT active (380..720 m), cull coarse TerrainMid quads inside +-120 m
		if not stitch_to_mid:
			_update_polar_hole_culling(cx, cz, CULL_QUAD_HALF)

		# Populate 65 x 65 @ 4.0 m visual vertices: reuse _height_buf directly if aligned with physics patch!
		var src_buf: PackedFloat32Array = _height_buf
		if not patch_active or absf(patch_center_xz.x - cx) > 0.01 or absf(patch_center_xz.y - cz) > 0.01:
			_fill_patch_fn.call(_vis_height_buf, PATCH_GRID, cx, cz, CELL_SIZE)
			src_buf = _vis_height_buf

		var x0 := cx - HALF_SPAN
		var z0 := cz - HALF_SPAN
		var idx := 0
		for iz in range(PATCH_GRID):
			var wz := z0 + float(iz) * CELL_SIZE
			var dz_abs := absf(wz - cz)
			for ix in range(PATCH_GRID):
				var wx := x0 + float(ix) * CELL_SIZE
				var h_true := src_buf[idx] * CELL_SIZE
				var py := h_true
				if not stitch_to_mid:
					var edge_d := maxf(absf(wx - cx), dz_abs)
					if edge_d > PURE_CORE_HALF:
						var sample := _sample_polar_coarse_height(wx, wz)
						var h_coarse: float = float(sample[0])
						var blend_t := _smoothstep_local(PURE_CORE_HALF, HALF_SPAN - 4.0, edge_d)
						py = lerpf(h_true, h_coarse, blend_t)
				_vis_verts[idx] = Vector3(wx, py, wz)
				_vis_uvs[idx] = Vector2(wx * 0.01, wz * 0.01)
				idx += 1

		# Compute smooth central-difference normals BEFORE any rim tuck (ZERO dark ribbon seam!)
		for iz in range(PATCH_GRID):
			var iz_m := maxi(iz - 1, 0)
			var iz_p := mini(iz + 1, PATCH_GRID - 1)
			var row_m := iz_m * PATCH_GRID
			var row_c := iz * PATCH_GRID
			var row_p := iz_p * PATCH_GRID
			var inv_dz := 1.0 / (float(iz_p - iz_m) * CELL_SIZE)
			for ix in range(PATCH_GRID):
				var ix_m := maxi(ix - 1, 0)
				var ix_p := mini(ix + 1, PATCH_GRID - 1)
				var nx := (_vis_verts[row_c + ix_m].y - _vis_verts[row_c + ix_p].y) / (float(ix_p - ix_m) * CELL_SIZE)
				var nz := (_vis_verts[row_m + ix].y - _vis_verts[row_p + ix].y) * inv_dz
				var inv_len := 1.0 / sqrt(nx * nx + 1.0 + nz * nz)
				_vis_normals[row_c + ix] = Vector3(nx * inv_len, inv_len, nz * inv_len)

		if stitch_to_mid:
			# Exact T-junction-free water-tight border stitch between ClipmapInner (4 m) & ClipmapMid (8 m):
			# 1. Copy exact position & normal from ClipmapMid on every even perimeter vertex
			for e in range(0, PATCH_GRID, 2):
				var me := e >> 1
				# North edge (iz = 0 -> iz_mid = MID_HOLE_MIN)
				var m_n := MID_HOLE_MIN * MID_GRID + (MID_HOLE_MIN + me)
				_vis_verts[e] = _clip_mid_verts[m_n]
				_vis_normals[e] = _clip_mid_normals[m_n]
				# South edge (iz = 64 -> iz_mid = MID_HOLE_MAX)
				var i_s := (PATCH_GRID - 1) * PATCH_GRID + e
				var m_s := MID_HOLE_MAX * MID_GRID + (MID_HOLE_MIN + me)
				_vis_verts[i_s] = _clip_mid_verts[m_s]
				_vis_normals[i_s] = _clip_mid_normals[m_s]
				# West edge (ix = 0 -> ix_mid = MID_HOLE_MIN)
				var i_w := e * PATCH_GRID
				var m_w := (MID_HOLE_MIN + me) * MID_GRID + MID_HOLE_MIN
				_vis_verts[i_w] = _clip_mid_verts[m_w]
				_vis_normals[i_w] = _clip_mid_normals[m_w]
				# East edge (ix = 64 -> ix_mid = MID_HOLE_MAX)
				var i_e := e * PATCH_GRID + (PATCH_GRID - 1)
				var m_e := (MID_HOLE_MIN + me) * MID_GRID + MID_HOLE_MAX
				_vis_verts[i_e] = _clip_mid_verts[m_e]
				_vis_normals[i_e] = _clip_mid_normals[m_e]
			# 2. Linearly interpolate odd perimeter vertices strictly onto ClipmapMid's 8 m edges -> ZERO crack!
			for o in range(1, PATCH_GRID - 1, 2):
				# North edge
				_vis_verts[o] = (_vis_verts[o - 1] + _vis_verts[o + 1]) * 0.5
				_vis_normals[o] = (_vis_normals[o - 1] + _vis_normals[o + 1]).normalized()
				# South edge
				var bs := (PATCH_GRID - 1) * PATCH_GRID + o
				_vis_verts[bs] = (_vis_verts[bs - 1] + _vis_verts[bs + 1]) * 0.5
				_vis_normals[bs] = (_vis_normals[bs - 1] + _vis_normals[bs + 1]).normalized()
				# West edge
				var bw := o * PATCH_GRID
				_vis_verts[bw] = (_vis_verts[(o - 1) * PATCH_GRID] + _vis_verts[(o + 1) * PATCH_GRID]) * 0.5
				_vis_normals[bw] = (_vis_normals[(o - 1) * PATCH_GRID] + _vis_normals[(o + 1) * PATCH_GRID]).normalized()
				# East edge
				var be := o * PATCH_GRID + (PATCH_GRID - 1)
				_vis_verts[be] = (_vis_verts[(o - 1) * PATCH_GRID + (PATCH_GRID - 1)] + _vis_verts[(o + 1) * PATCH_GRID + (PATCH_GRID - 1)]) * 0.5
				_vis_normals[be] = (_vis_normals[(o - 1) * PATCH_GRID + (PATCH_GRID - 1)] + _vis_normals[(o + 1) * PATCH_GRID + (PATCH_GRID - 1)]).normalized()
		else:
			# Solo mode (380..720 m): gently tuck ONLY the outermost 1-ring border downward by 0.08 m AFTER normals
			for i in range(PATCH_GRID):
				_vis_verts[i].y -= 0.08
				_vis_verts[(PATCH_GRID - 1) * PATCH_GRID + i].y -= 0.08
				if i > 0 and i < PATCH_GRID - 1:
					_vis_verts[i * PATCH_GRID].y -= 0.08
					_vis_verts[i * PATCH_GRID + (PATCH_GRID - 1)].y -= 0.08

		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = _vis_verts
		arrays[Mesh.ARRAY_NORMAL] = _vis_normals
		arrays[Mesh.ARRAY_TEX_UV] = _vis_uvs
		arrays[Mesh.ARRAY_INDEX] = _vis_indices

		_vis_mesh.clear_surfaces()
		_vis_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		visual_patch_mi.visible = true
		last_visual_rebuild_usec = Time.get_ticks_usec() - tv0


	func _restore_culled_polar_quads() -> void:
		if not _culled_mid_quads.is_empty():
			for qkey: int in _culled_mid_quads.keys():
				var r_idx := qkey >> 8
				var k := qkey & 0xFF
				var ptr := ((r_idx - _SHADOW_RING_SPLIT) * _N_ANG + k) * 6
				for t in range(6):
					_mid_live_indices[ptr + t] = _mid_base_indices[ptr + t]
			_culled_mid_quads.clear()
			_upload_polar_mesh(_mid_mi, _mid_verts, _mid_normals, _mid_uvs, _mid_live_indices)

		if not _culled_far_quads.is_empty():
			for qkey: int in _culled_far_quads.keys():
				var r_idx := qkey >> 8
				var k := qkey & 0xFF
				var ptr := ((r_idx - _MID_RING_SPLIT) * _N_ANG + k) * 6
				for t in range(6):
					_far_live_indices[ptr + t] = _far_base_indices[ptr + t]
			_culled_far_quads.clear()
			_upload_polar_mesh(_far_mi, _far_verts, _far_normals, _far_uvs, _far_live_indices)


	func _update_polar_hole_culling(cx: float, cz: float, cull_half: float) -> void:
		var r_c := sqrt((cx - _PAD_CX) * (cx - _PAD_CX) + (cz - _PAD_CZ) * (cz - _PAD_CZ))
		var margin := cull_half * 1.48 + 96.0
		var d_min := maxf(r_c - _PAD_HX - margin, 0.0)
		var d_max := r_c - _PAD_HX + margin
		var r_lo := maxi(_find_ring_index(d_min), _SHADOW_RING_SPLIT)
		var r_hi := mini(_find_ring_index(d_max) + 1, _N_RINGS - 1)

		var new_mid: Dictionary = {}
		var new_far: Dictionary = {}
		for r_idx in range(r_lo, r_hi + 1):
			var row0 := r_idx * _N_ANG
			var row1 := (r_idx + 1) * _N_ANG
			for k in range(_N_ANG):
				var k1 := (k + 1) % _N_ANG
				var p00 := _polar_all_verts[row0 + k]
				if absf(p00.x - cx) > cull_half or absf(p00.z - cz) > cull_half:
					continue
				var p10 := _polar_all_verts[row1 + k]
				if absf(p10.x - cx) > cull_half or absf(p10.z - cz) > cull_half:
					continue
				var p11 := _polar_all_verts[row1 + k1]
				if absf(p11.x - cx) > cull_half or absf(p11.z - cz) > cull_half:
					continue
				var p01 := _polar_all_verts[row0 + k1]
				if absf(p01.x - cx) > cull_half or absf(p01.z - cz) > cull_half:
					continue
				var qkey := (r_idx << 8) | k
				if r_idx < _MID_RING_SPLIT:
					new_mid[qkey] = true
				else:
					new_far[qkey] = true

		# Apply differential updates to TerrainMid index buffer
		if _sync_culled_set(_culled_mid_quads, new_mid, _SHADOW_RING_SPLIT, _mid_base_indices, _mid_live_indices):
			_upload_polar_mesh(_mid_mi, _mid_verts, _mid_normals, _mid_uvs, _mid_live_indices)

		# Apply differential updates to TerrainFar index buffer
		if _sync_culled_set(_culled_far_quads, new_far, _MID_RING_SPLIT, _far_base_indices, _far_live_indices):
			_upload_polar_mesh(_far_mi, _far_verts, _far_normals, _far_uvs, _far_live_indices)


	func _sync_culled_set(
		cur_set: Dictionary,
		new_set: Dictionary,
		ring_offset: int,
		base_idx: PackedInt32Array,
		live_idx: PackedInt32Array
	) -> bool:
		var dirty := false
		# Restore quads no longer inside the patch hole
		for qkey: int in cur_set.keys():
			if not new_set.has(qkey):
				var r_idx := qkey >> 8
				var k := qkey & 0xFF
				var ptr := ((r_idx - ring_offset) * _N_ANG + k) * 6
				for t in range(6):
					live_idx[ptr + t] = base_idx[ptr + t]
				cur_set.erase(qkey)
				dirty = true
		# Degenerate newly culled quads (zero-area tris discarded instantly by GPU setup)
		for qkey: int in new_set.keys():
			if not cur_set.has(qkey):
				var r_idx := qkey >> 8
				var k := qkey & 0xFF
				var ptr := ((r_idx - ring_offset) * _N_ANG + k) * 6
				var v0 := base_idx[ptr]
				for t in range(6):
					live_idx[ptr + t] = v0
				cur_set[qkey] = true
				dirty = true
		return dirty


	func _upload_polar_mesh(
		mi: MeshInstance3D,
		verts: PackedVector3Array,
		normals: PackedVector3Array,
		uvs: PackedVector2Array,
		indices: PackedInt32Array
	) -> void:
		if mi == null or mi.mesh == null:
			return
		var am := mi.mesh as ArrayMesh
		if am == null:
			return
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_INDEX] = indices
		am.clear_surfaces()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)


	func _find_ring_index(d: float) -> int:
		var lo := 0
		var hi := _N_RINGS - 1
		while lo < hi:
			var mid := (lo + hi + 1) >> 1
			if _polar_ring_dists[mid] <= d:
				lo = mid
			else:
				hi = mid - 1
		return lo


	func _find_ray_index(rel_ang: float) -> int:
		var lo := 0
		var hi := _N_ANG - 1
		while lo < hi:
			var mid := (lo + hi + 1) >> 1
			if _polar_ray_angles[mid] <= rel_ang:
				lo = mid
			else:
				hi = mid - 1
		return lo


	## Samples the exact barycentric Y height on the underlying TerrainMid/TerrainFar polar mesh
	## at world (wx, wz) plus whether that polar quad is currently culled: returns [height_y, is_culled].
	func _sample_polar_coarse_height(wx: float, wz: float) -> Array:
		var dx := wx - _PAD_CX
		var dz := wz - _PAD_CZ
		var r_cur := sqrt(dx * dx + dz * dz)
		var d := maxf(r_cur - _PAD_HX, 0.0)
		var r_idx := clampi(_find_ring_index(d), _SHADOW_RING_SPLIT, _N_RINGS - 1)
		var rel_ang := fposmod(atan2(dz, dx) - _polar_ray_ang0, TAU)
		var k := _find_ray_index(rel_ang)
		var k1 := (k + 1) % _N_ANG

		var row0 := r_idx * _N_ANG
		var row1 := (r_idx + 1) * _N_ANG
		var p00 := _polar_all_verts[row0 + k]
		var p10 := _polar_all_verts[row1 + k]
		var p11 := _polar_all_verts[row1 + k1]
		var p01 := _polar_all_verts[row0 + k1]

		var qkey := (r_idx << 8) | k
		var is_culled := _culled_mid_quads.has(qkey) if r_idx < _MID_RING_SPLIT else _culled_far_quads.has(qkey)

		# Exact 2D barycentric interpolation against the two triangles (p00,p10,p11) & (p00,p11,p01)
		var h := _barycentric_tri_y(wx, wz, p00, p10, p11)
		if is_nan(h):
			h = _barycentric_tri_y(wx, wz, p00, p11, p01)
		if is_nan(h):
			# Fallback bilinear on boundary precision edge
			h = (p00.y + p10.y + p11.y + p01.y) * 0.25
		return [h, is_culled]


	func _barycentric_tri_y(px: float, pz: float, a: Vector3, b: Vector3, c: Vector3) -> float:
		var v0x := b.x - a.x
		var v0z := b.z - a.z
		var v1x := c.x - a.x
		var v1z := c.z - a.z
		var v2x := px - a.x
		var v2z := pz - a.z
		var denom := v0x * v1z - v1x * v0z
		if absf(denom) < 1e-8:
			return NAN
		var inv_d := 1.0 / denom
		var u := (v2x * v1z - v1x * v2z) * inv_d
		var v := (v0x * v2z - v2x * v0z) * inv_d
		if u >= -0.02 and v >= -0.02 and (u + v) <= 1.02:
			var w := 1.0 - u - v
			return a.y * w + b.y * u + c.y * v
		return NAN


	# -----------------------------------------------------------------------
	# UNIFIED FIXED PER-CELL SLOT-SLICE ROCK POOL (0 m..10 km, ZERO TELEPORTING EVER!)
	# -----------------------------------------------------------------------

	func get_slot_write_gen(tier_i: int, mm_idx: int) -> int:
		return _slot_write_gen[tier_i][mm_idx]


	func get_slot_transform(tier_i: int, mm_idx: int) -> Transform3D:
		return (_slot_transforms[tier_i] as Array[Transform3D])[mm_idx]


	func _clear_cell_slot_slices(slot_id: int) -> void:
		for ti in range(6):
			var cap := _slice_caps[ti]
			var base_idx := slot_id * cap
			var mm := streaming_rock_mmis[ti].multimesh
			var gen_arr: PackedInt32Array = _slot_write_gen[ti]
			var xf_arr: Array[Transform3D] = _slot_transforms[ti]
			for k in range(cap):
				var idx := base_idx + k
				mm.set_instance_transform(idx, _zero_xform)
				gen_arr[idx] += 1
				xf_arr[idx] = _zero_xform


	func _write_cell_to_slot(slot_id: int, cell_rocks: Array[Dictionary]) -> void:
		var local_counts: Array[int] = [0, 0, 0, 0, 0, 0]
		for rec: Dictionary in cell_rocks:
			var ti: int = int(rec["tier"])
			var cap := _slice_caps[ti]
			if local_counts[ti] >= cap:
				continue
			var mm_idx := slot_id * cap + local_counts[ti]
			var mm := streaming_rock_mmis[ti].multimesh
			var xf: Transform3D = rec["transform"]
			mm.set_instance_transform(mm_idx, xf)
			mm.set_instance_color(mm_idx, rec["color"])
			_slot_write_gen[ti][mm_idx] += 1
			(_slot_transforms[ti] as Array[Transform3D])[mm_idx] = xf
			rec["slot_id"] = slot_id
			rec["mm_index"] = mm_idx
			rec["write_gen"] = _slot_write_gen[ti][mm_idx]
			local_counts[ti] += 1
		# Zero any unused tail entries in this cell's fixed slice
		for ti in range(6):
			var cap := _slice_caps[ti]
			var mm := streaming_rock_mmis[ti].multimesh
			var gen_arr: PackedInt32Array = _slot_write_gen[ti]
			var xf_arr: Array[Transform3D] = _slot_transforms[ti]
			var base_idx := slot_id * cap
			for k in range(local_counts[ti], cap):
				var idx := base_idx + k
				mm.set_instance_transform(idx, _zero_xform)
				gen_arr[idx] += 1
				xf_arr[idx] = _zero_xform


	func _update_rock_grid_window(center_cell: Vector2i, force: bool) -> void:
		last_rock_cell = center_cell
		rock_rebuild_count += 1

		var center_w := Vector2(
			(float(center_cell.x) + 0.5) * ROCK_CELL_SIZE,
			(float(center_cell.y) + 0.5) * ROCK_CELL_SIZE
		)
		var act_dist_sq := ROCK_ACTIVATE_DIST * ROCK_ACTIVATE_DIST
		var evict_dist_sq := ROCK_EVICT_DIST * ROCK_EVICT_DIST

		# 1. Evict ONLY cells that have drifted outside ROCK_EVICT_DIST (166 m hysteresis).
		#    Staying cells' slots & MultiMesh indices are NEVER touched or re-indexed!
		var to_evict: Array[Vector2i] = []
		for existing_key: Vector2i in _cell_to_slot.keys():
			if force:
				to_evict.append(existing_key)
			else:
				var cw := Vector2((float(existing_key.x) + 0.5) * ROCK_CELL_SIZE, (float(existing_key.y) + 0.5) * ROCK_CELL_SIZE)
				if cw.distance_squared_to(center_w) > evict_dist_sq:
					to_evict.append(existing_key)
		for ev_key: Vector2i in to_evict:
			var sid: int = int(_cell_to_slot[ev_key])
			_clear_cell_slot_slices(sid)
			_free_slots.append(sid)
			_cell_to_slot.erase(ev_key)
			_active_cells.erase(ev_key)

		# 2. Populate ONLY newly entered cells within ROCK_ACTIVATE_DIST (148 m) into free pool slots
		for dz_c in range(-ROCK_WINDOW_RADIUS, ROCK_WINDOW_RADIUS + 1):
			for dx_c in range(-ROCK_WINDOW_RADIUS, ROCK_WINDOW_RADIUS + 1):
				var key := Vector2i(center_cell.x + dx_c, center_cell.y + dz_c)
				if _cell_to_slot.has(key):
					continue # ALREADY ACTIVE -> ZERO mutation, ZERO teleporting!
				var cw := Vector2((float(key.x) + 0.5) * ROCK_CELL_SIZE, (float(key.y) + 0.5) * ROCK_CELL_SIZE)
				if cw.distance_squared_to(center_w) > act_dist_sq:
					continue
				if _free_slots.is_empty():
					continue
				var sid: int = _free_slots.pop_back()
				var cell_rocks := _generate_world_rock_cell(key)
				_write_cell_to_slot(sid, cell_rocks)
				_cell_to_slot[key] = sid
				_active_cells[key] = cell_rocks

		# 3. Update custom_aabb across all 6 global MultiMeshes so frustum culling covers the entire active window
		var min_y: float = 1e9
		var max_y: float = -1e9
		for key: Vector2i in _active_cells.keys():
			var cell_rocks: Array = _active_cells[key]
			for rec: Dictionary in cell_rocks:
				var ry_v: float = float(rec["y"])
				if ry_v < min_y:
					min_y = ry_v
				if ry_v > max_y:
					max_y = ry_v
		if min_y > max_y:
			min_y = -60.0
			max_y = 30.0
		var bounds := AABB(
			Vector3(center_w.x - 210.0, min_y - 16.0, center_w.y - 210.0),
			Vector3(420.0, (max_y - min_y) + 36.0, 420.0)
		)
		for ti in range(6):
			streaming_rock_mmis[ti].custom_aabb = bounds


	func _generate_world_rock_cell(cell: Vector2i) -> Array[Dictionary]:
		var out: Array[Dictionary] = []
		# Deterministic avalanche hash purely from immutable integer world cell (gx, gz)
		var h: int = (cell.x * 73856093) ^ (cell.y * 19349663) ^ 0x51A7B3C9
		h = ((h >> 16) ^ h) * 0x45D9F3B
		h = ((h >> 16) ^ h) & 0x7FFFFFFF
		var rng := RandomNumberGenerator.new()
		rng.seed = h

		var x_min := float(cell.x) * ROCK_CELL_SIZE
		var z_min := float(cell.y) * ROCK_CELL_SIZE
		var cell_cx := x_min + ROCK_CELL_SIZE * 0.5
		var cell_cz := z_min + ROCK_CELL_SIZE * 0.5

		# Crater ejecta blanket boost (concentrates modest hero boulders along NASA crater rims!)
		var ejecta_boost: float = float(_ejecta_fn.call(cell_cx, cell_cz)) if _ejecta_fn.is_valid() else 1.0
		var crater_t := clampf((ejecta_boost - 1.0) / 1.2, 0.0, 1.0)

		# Realistic Arcadia Planitia stone size distribution (~60% less clutter, ~80%+ < 10 cm!):
		#  - 4..7 multi-stone < 10 cm angular pebble patches (Rock_CobbleCluster_06, tier 5)
		#  - 2..4 tiny individual < 10 cm angular stones (Rock_Angular_01/02, tier 0/1)
		#  - 1..2 modest 12..26 cm half-buried cobbles (Rock_Slab_04 / Angular, tier 3/0/1)
		#  - 0..1 rare 0.35..0.68 m 2048^2 hero boulder on open plains (1..3 on crater rims!)
		var n_clusters := rng.randi_range(6, 10)
		var n_pebbles := rng.randi_range(2, 4)
		var n_cobbles := rng.randi_range(1, 2) + (1 if crater_t > 0.35 and rng.randf() < crater_t else 0)
		var n_heroes := (1 if rng.randf() < (0.34 + crater_t * 0.62) else 0) + (1 if crater_t > 0.45 and rng.randf() < crater_t * 0.75 else 0)

		var rock_specs: Array = [] # [tier_i, size_class (0=<10cm, 1=cobble, 2=hero), sc_min, sc_max, excl_margin]
		for _i in range(n_clusters):
			rock_specs.append([5, 0, 0.92, 1.38, 1.4])
		for _i in range(n_pebbles):
			rock_specs.append([0 if rng.randf() < 0.5 else 1, 0, 0.042, 0.066, 1.4])
		for _i in range(n_cobbles):
			var ct_roll := rng.randf()
			var ct: int = 3 if ct_roll < 0.56 else (0 if ct_roll < 0.78 else 1)
			rock_specs.append([ct, 1, 0.11, 0.19, 2.2])
		for _i in range(n_heroes):
			var ht_roll := rng.randf()
			var ht: int = 2 if ht_roll < 0.50 else 4
			var h_max := lerpf(0.38, 0.52, crater_t)
			rock_specs.append([ht, 2, 0.22, h_max, 3.2])

		var tier_used: Array[int] = [0, 0, 0, 0, 0, 0]
		for idx in range(rock_specs.size()):
			var spec: Array = rock_specs[idx]
			var tier_i: int = int(spec[0])
			var size_cls: int = int(spec[1])
			var sc_min: float = float(spec[2])
			var sc_max: float = float(spec[3])
			var excl_m: float = float(spec[4])

			var rx := x_min + rng.randf() * ROCK_CELL_SIZE
			var rz := z_min + rng.randf() * ROCK_CELL_SIZE
			var sc_base := lerpf(sc_min, sc_max, pow(rng.randf(), 1.5))
			var sc := Vector3(
				sc_base * rng.randf_range(0.86, 1.18),
				sc_base * rng.randf_range(0.78, 1.12),
				sc_base * rng.randf_range(0.86, 1.18)
			)
			var yaw := rng.randf() * TAU
			var tilt_x := rng.randf_range(-0.10, 0.10) if tier_i != 5 else rng.randf_range(-0.02, 0.02)
			var tilt_z := rng.randf_range(-0.10, 0.10) if tier_i != 5 else rng.randf_range(-0.02, 0.02)
			var tint_t := rng.randf()
			var tint_mul := rng.randf_range(0.86, 1.08)

			if tier_used[tier_i] >= _slice_caps[tier_i]:
				continue
			if bool(_excl_fn.call(rx, rz, excl_m)):
				continue

			var ry: float = float(_height_fn.call(rx, rz))
			var n: Vector3 = _normal_fn.call(rx, rz, 1.0)

			var asset_idx := mini(tier_i, _rock_assets.size() - 1)
			var ra: Dictionary = _rock_assets[asset_idx]
			var mesh_min_y: float = float(ra.get("min_y", -0.28))
			var mesh_max_y: float = float(ra.get("max_y", 1.20))
			var mesh_half_h: float = float(ra.get("half_h", 0.55))
			var mesh_rad: float = float(ra.get("radius", 0.80))

			# Grounding & slope alignment:
			#  - Rock_CobbleCluster_06 (tier 5): 11-stone < 10 cm flat pebble patch -> align STRICTLY to
			#    surface normal n with tiny 0.012 m burial so every pebble stays visible & zero-floating on slopes!
			#  - Individual stones & hero boulders: true tangent-slope burial -> ZERO floating even on 42 deg crater rims!
			var slope_tan := sqrt(maxf(1.0 - n.y * n.y, 0.0)) / maxf(n.y, 0.25)
			var rock_half_h := sc.y * mesh_half_h
			var rock_rad := maxf(sc.x, sc.z) * mesh_rad
			var up_vec: Vector3
			var embed: float
			if tier_i == 5:
				up_vec = n.normalized()
				embed = 0.012 * sc.y + slope_tan * 0.016
			else:
				up_vec = n.lerp(Vector3.UP, 0.42).normalized()
				embed = rock_half_h * 0.22 + slope_tan * rock_rad * 0.82

			var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
			var right := up_vec.cross(fwd).normalized()
			fwd = right.cross(up_vec).normalized()
			var basis := Basis(right, up_vec, fwd).rotated(right, tilt_x).rotated(fwd, tilt_z).scaled(sc)

			var pos := Vector3(rx, ry - embed, rz)
			var c_dark := Color(0.42, 0.40, 0.39)
			var c_rust := Color(0.92, 0.74, 0.62)
			var col := c_dark.lerp(c_rust, tint_t * 0.85) * tint_mul

			# Physical above-ground stone height in meters (for < 10 cm distribution telemetry)
			var phys_height_m: float = maxf((mesh_max_y * sc.y) - embed, 0.02)
			if tier_i == 5:
				phys_height_m = clampf(0.055 * sc.y, 0.03, 0.09)

			# Sample downhill edge ground height for exact regression verification
			var dh_dir := Vector2(-n.x, -n.z)
			var dh_ground := ry
			if dh_dir.length_squared() > 1e-6:
				var probe_r := 0.06 if tier_i == 5 else rock_rad
				dh_dir = dh_dir.normalized() * probe_r
				dh_ground = float(_height_fn.call(rx + dh_dir.x, rz + dh_dir.y))
			var rock_bottom_y := pos.y + mesh_min_y * sc.y

			tier_used[tier_i] += 1
			out.append({
				"cell": cell,
				"id": idx,
				"tier": tier_i,
				"size_class": size_cls,
				"size_m": phys_height_m,
				"slot_id": -1,
				"mm_index": -1,
				"x": pos.x,
				"y": pos.y,
				"z": pos.z,
				"ground_y": ry,
				"downhill_ground_y": dh_ground,
				"bottom_y": rock_bottom_y,
				"ejecta_boost": ejecta_boost,
				"transform": Transform3D(basis, pos),
				"color": col,
			})
		return out


	func _smoothstep_local(edge0: float, edge1: float, x: float) -> float:
		var t := clampf((x - edge0) / (edge1 - edge0), 0.0, 1.0)
		return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# FAST DETERMINISTIC PURE-MATH NOISE HELPERS (zero allocations)
# ---------------------------------------------------------------------------

static func _smoothstep(edge0: float, edge1: float, x: float) -> float:
	var t := clampf((x - edge0) / (edge1 - edge0), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


static func _hash21(px: float, pz: float) -> float:
	var a := px * 0.1031
	a -= floorf(a)
	var b := pz * 0.1031
	b -= floorf(b)
	var d := a * (b + 33.33) + b * (a + 33.33)
	var v := (a + d) * (b + d)
	return v - floorf(v)


static func _vnoise(px: float, pz: float) -> float:
	var ix := floorf(px)
	var iz := floorf(pz)
	var fx := px - ix
	var fz := pz - iz
	var ux := fx * fx * (3.0 - 2.0 * fx)
	var uz := fz * fz * (3.0 - 2.0 * fz)
	var a := _hash21(ix, iz)
	var b := _hash21(ix + 1.0, iz)
	var c := _hash21(ix, iz + 1.0)
	var d := _hash21(ix + 1.0, iz + 1.0)
	return lerpf(lerpf(a, b, ux), lerpf(c, d, ux), uz)
