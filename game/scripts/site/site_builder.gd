extends Node3D
## H2 program mockup — vault shells, walkable floors, program from docs/art/HAB_PROGRAM.md

const SlideDoorScript := preload("res://scripts/site/slide_door.gd")
const LightSwitchScript := preload("res://scripts/site/light_switch.gd")
const AirlockControllerScript := preload("res://scripts/site/airlock_controller.gd")
const AirlockButtonScript := preload("res://scripts/site/airlock_button.gd")
const TunnelMotionLightScript := preload("res://scripts/site/tunnel_motion_light.gd")
const PlanarMirrorScript := preload("res://scripts/site/planar_mirror.gd")
const HabUtilitiesBuilder := preload("res://scripts/site/hab_utilities_builder.gd")
const MarsLandscapeBuilder := preload("res://scripts/site/mars_landscape_builder.gd")
const MarsSurfaceInfraBuilder := preload("res://scripts/site/mars_surface_infra_builder.gd")
const HydroLabManagerScript := preload("res://scripts/hydro/hydro_lab_manager.gd")
const HabBedControllerScript := preload("res://scripts/site/hab_bed_controller.gd")
const HabFixturesControllerScript := preload("res://scripts/site/hab_fixtures_controller.gd")
const MarsClockScript := preload("res://scripts/world/mars_clock.gd")
const LavacreteShader := preload("res://shaders/lavacrete_wall.gdshader")
const HabFloorShader := preload("res://shaders/hab_floor.gdshader")
const TunnelBrickShader := preload("res://shaders/tunnel_brick.gdshader")
const MarsRegolithShader := preload("res://shaders/mars_regolith.gdshader")
const MarsSkyShader := preload("res://shaders/mars_sky.gdshader")

const MARS := Color(0.55, 0.32, 0.18)
const CONCRETE := Color(0.62, 0.58, 0.52)
const CONCRETE_DARK := Color(0.42, 0.38, 0.34)
const PLAYER_TINT := Color(0.55, 0.62, 0.48)
const STEEL := Color(0.35, 0.38, 0.42)
const DOOR := Color(0.76, 0.73, 0.68) # matte warm ceramic-titanium architectural door leaf
const OPEN_FLOOR := Color(0.58, 0.52, 0.42)
const LAB_FLOOR := Color(0.35, 0.5, 0.38)
const UTIL_FLOOR := Color(0.45, 0.42, 0.38)
const LABEL_COLOR := Color(0.95, 0.92, 0.85)
## E–W stair in center common near private/common line (constant Z, run along X)
const STAIR_Z := 1.35
const LIVING_Y := 0.12
const LIVING_WALL_H := 2.55
const ROOF_WALL_EXTRA_H := 1.55 ## Extend printed walls/coves past max vault crown so CSG roof cutter trims them seamlessly
const BASEMENT_Y := -2.75
const FLOOR_T := 0.14
const LIVING_FLOOR_T := 0.34 ## 34 cm real structural inter-floor deck (precast planks + joists; top=+0.19, underside=-0.15)
const BASEMENT_CEIL_Y := LIVING_Y + FLOOR_T * 0.5 - LIVING_FLOOR_T ## -0.15 m basement ceiling soffit
const STAIR_WIDTH := 1.25
const STAIR_RISE := 0.24
const STAIR_RUN := 0.16
## H2 clear interior (inner faces of the continuous printed shell)
const H2_X0 := -11.0
const H2_X1 := 11.0
const H2_Z0 := -5.1
const H2_Z1 := 5.5
const WALL_T := 0.30
const CORNER_R := WALL_T * 0.5 ## exterior + interior fillet radius = half wall width
const PART_R := WALL_T * 0.5
const PRINT := Color(0.58, 0.42, 0.32) # lavacrete — shell + partitions same print
const HAB_SPACING_X := 30.0 ## Center-to-center spacing for aligned H1 (-30), H2 (0), H3 (+30)
const TUNNEL_R_IN := 1.32 ## Circular brick tunnel inner radius (2.34 m headroom, 1.68 m flat floor)
const TUNNEL_R_OUT := 1.50
const TUNNEL_Y_C := -1.66
const TUNNEL_DOOR_W := 1.00
const TUNNEL_DOOR_H := 2.10
const TUNNEL_TRIGGER_INSET := 0.38 ## Tight doorframe inset (capsule r=0.35 m -> trips ~3 cm past doorframe, stays OFF in basement spine)
const SPINE_FLOOR_COL := Color(0.38, 0.37, 0.36)

## All H2-class print walls union into one CSG per hab so the player sees no seams
var _print_csg: CSGCombiner3D = null
var _print_csgs: Array[CSGCombiner3D] = []
var _print_mat: Material = null
var _roof_print_mat: Material = null
var _tunnel_brick_mat: Material = null
var _floor_mats: Dictionary = {}
var _std_mats: Dictionary = {}
var _emissive_mats: Dictionary = {}
var _pbr_tex_sets: Dictionary = {}
var _pbr_mats: Dictionary = {}
var _mesh_cache: Dictionary = {}
var _cove_keys: Dictionary = {}
var _bullnose_keys: Dictionary = {}
const NIGHT_DIM_MIN := 0.50 ## Interior light brightness multiplier during Mars night (50% of daytime default)
const NIGHT_DIM_LOW_ELEV_DEG := -6.0 ## Civil twilight lower bound (full night dimming at/below -6 deg)
const NIGHT_DIM_HIGH_ELEV_DEG := 4.0 ## Full daytime brightness at/above +4 deg sun elevation

var _stair_bounces: Array[Dictionary] = []
var _ambient_zones: Array[Dictionary] = []
var _dimmable_fixtures: Array[Dictionary] = []
var _airlock_dimmables: Array[Dictionary] = []
var _tunnel_motions: Array[Dictionary] = []
var _hab_light_groups: Array[Dictionary] = []
var _ext_dir_lights: Node3D = null
var _sky_fill_1: DirectionalLight3D = null
var _sky_fill_2: DirectionalLight3D = null
var _mars_ground_root: Node3D = null
var _surface_infra_root: Node3D = null
var _ext_surface_infra_children: Array[Node3D] = []
var _world_env: WorldEnvironment = null
var _block1_tunnels: Array[Dictionary] = []
var _static_shell_baked: bool = false
var _last_cull_cam_pos: Vector3 = Vector3(1e9, 1e9, 1e9)
var _cull_dirty: bool = true
var _probe_prime_queue: Array[ReflectionProbe] = []
var _priming_probe: ReflectionProbe = null
var _priming_frames_left: int = 0
var _cur_hab_doors: Dictionary = {}
var _hab_doors: Dictionary = {}
var _last_day_t: float = -1.0
var _last_night_dim: float = -1.0
var mars_clock: Node = null
var _mars_ground_mat: ShaderMaterial = null
var _h1_gym_treadmill_pivot: Node3D = null
var _h1_gym_bike_pivot: Node3D = null
var _h1_gym_treadmill_target_deg: float = 86.0
var _h1_gym_bike_target_deg: float = 82.0
var _h1_gym_treadmill_in_use: bool = false
var _h1_gym_bike_in_use: bool = false
var _block2_tiein_bulkhead: Node3D = null
var _block2_tjunction_root: Node3D = null
var _block2_h6_west_bulkhead: Node3D = null
var _tunnel_brick_mats: Dictionary = {} # z_center key -> ShaderMaterial
var _unpowered_habs: Dictionary = {} # hab_name -> true while Block 2 hab lights_powered == false
var _cur_hab_tag: String = ""
var _cur_empty_block2: bool = false
var _cur_furn_groups: Dictionary = {}
var _block2_built: bool = false
var _block2_habs: Array[Dictionary] = []
var _block2_ew_tunnels: Array[Node3D] = []
var _block2_ew_tunnels_visible: bool = false
var _block2_ns_tiein_open: bool = false
const BLOCK2_HAB_Z := 30.0
const BLOCK2_HAB_XS := [-30.0, 0.0, 30.0]
const BLOCK2_HAB_NAMES := ["H4", "H5", "H6"]
const BLOCK2_FURNITURE_ORDER := ["berth1", "berth2", "berth3", "berth4", "hygiene", "galley_dining", "lounge", "basement_benches"]
const BLOCK2_ROOF_PANEL_COUNT := 12
var _block2_roof_panel_counts: Dictionary = {} # hab_name -> int (0..12)
var _curved_roof_panel_meshes: Dictionary = {} # panel_index (0..11) -> ArrayMesh
var _occupancy_rooms: Dictionary = {} # "<hab>:<zone_id>" -> room lighting & bounds metadata
var _npc_room_occupancy: Dictionary = {} # "<hab>:<zone_id>" -> int awake NPC count
var _last_occ_obs_pos: Vector3 = Vector3(1e9, 1e9, 1e9)
var _occ_dirty: bool = true
var _hydro_mgr: Node3D = null
var _h2_produce_whiteboard_lbl: Label3D = null
var _h2_econ_bound: bool = false
var _h1_safety_sol_lbl: Label3D = null
var _h1_safety_last_sol: int = -1
var _fixtures_ctrl: HabFixturesControllerScript = null

const LIVING_GLB_H2_MOSS_CREDENZA := "res://assets/props/living/living_h2_keiko_moss_credenza.glb"
const LIVING_GLB_H3_GAME_TABLE := "res://assets/props/living/living_h3_elena_game_table.glb"
const LIVING_GLB_H3_CERAMICS := "res://assets/props/living/living_h3_mei_basalt_ceramics.glb"

const LAB_GLB_H1_CNC := "res://assets/props/labs/lab_h1_nadya_cnc_5axis.glb"
const LAB_GLB_H1_GRINDER_DRILL := "res://assets/props/labs/lab_h1_shop_grinder_drill.glb"
const LAB_GLB_H3_MEI_KILN := "res://assets/props/labs/lab_h3_mei_basalt_kiln.glb"
const LAB_GLB_H3_MEI_POTTERY := "res://assets/props/labs/lab_h3_mei_pottery_station.glb"
const LAB_GLB_H2_KEIKO_BENCH := "res://assets/props/labs/lab_h2_keiko_synbio_bench.glb"
const LAB_GLB_H2_TESSA_BENCH := "res://assets/props/labs/lab_h2_tessa_icp_assay_bench.glb"
const LAB_GLB_H2_KWAME_BENCH := "res://assets/props/labs/lab_h2_kwame_petrology_bench.glb"

const LIVING_GLB_LOUNGE_SOFA := "res://assets/props/living/hab_lounge_sofa.glb"
const LIVING_GLB_LOUNGE_ARMCHAIR := "res://assets/props/living/hab_lounge_armchair.glb"
const FURN_GLB_HYGIENE_HERO := "res://assets/props/furniture/hab_hygiene_hero.glb"
const DRINK_GLB_CERAMIC_MUG := "res://assets/props/drinkware/drink_ceramic_mug.glb"
const DRINK_GLB_TIST_MUG := "res://assets/props/drinkware/drink_tist_mug.glb"
const DRINK_GLB_TRAVEL_THERMOS := "res://assets/props/drinkware/drink_travel_thermos.glb"
const DRINK_GLB_GLASS_TUMBLER := "res://assets/props/drinkware/drink_glass_tumbler.glb"
const DRINK_GLB_SPORTS_BOTTLE := "res://assets/props/drinkware/drink_sports_bottle.glb"
const DRINK_GLB_STEEL_CARAFE := "res://assets/props/drinkware/drink_steel_carafe.glb"
const DRINK_GLB_V60_CARAFE := "res://assets/props/drinkware/drink_v60_carafe.glb"

func _ready() -> void:
	print("SiteBuilder: building blockout…")
	add_to_group("h1_gym_controller")
	add_to_group("room_occupancy_lighting")
	_fixtures_ctrl = HabFixturesControllerScript.new()
	_fixtures_ctrl.name = "HabFixturesController"
	add_child(_fixtures_ctrl)
	_build_ground()
	MarsSurfaceInfraBuilder.build_surface_infrastructure(self, MarsLandscapeBuilder.sample_terrain_height)
	_surface_infra_root = get_node_or_null("MarsSurfaceInfrastructure") as Node3D
	_ext_surface_infra_children.clear()
	if _surface_infra_root != null:
		# Collect ONLY static exterior surface facilities for sealed-hab PVS culling — NEVER hide
		# Hab1CrewRoutines (11 indoor crew across H1/H2/H3) or Wave2ConstructionSite / dynamic Wave 2
		# equipment whose .visible is actively managed by Wave2ConstructionController!
		for ch in _surface_infra_root.get_children():
			if (
				ch is Node3D
				and ch.name != "Hab1CrewRoutines"
				and ch.name != "Wave2ConstructionSite"
				and ch.name != "Autonomous_Regolith_Excavator"
				and ch.name != "Stowed_Lavacrete_3D_Gantry"
				and not ch.is_in_group("outpost_crew_routines")
			):
				_ext_surface_infra_children.append(ch as Node3D)
	_build_hab_instance("H1", -HAB_SPACING_X, false, true)
	_build_hab_instance("H2 PLAYER", 0.0, true, true)
	_build_hab_instance("H3", HAB_SPACING_X, true, true)
	var ox := H2_X1 + WALL_T # outer E/W shell offset from hab center (11.30 m)
	_build_tunnel(-HAB_SPACING_X + ox, -ox, "Tunnel_H1_H2", "← H1  ·  TUNNEL  ·  H2 →", "H1", "H2_PLAYER")
	_build_tunnel(ox, HAB_SPACING_X - ox, "Tunnel_H2_H3", "← H2  ·  TUNNEL  ·  H3 →", "H2_PLAYER", "H3")
	_build_east_tjunction_stub(HAB_SPACING_X + ox, HAB_SPACING_X * 2.0 - ox, 0.0, "Tunnel_H3_EastStub", "H3", true, false, self)
	_block1_tunnels.clear()
	for tspec in [
		{"name": "Tunnel_H1_H2", "hab_a": "H1", "hab_b": "H2_PLAYER", "x0": -HAB_SPACING_X + ox, "x1": -ox},
		{"name": "Tunnel_H2_H3", "hab_a": "H2_PLAYER", "hab_b": "H3", "x0": ox, "x1": HAB_SPACING_X - ox},
		{"name": "Tunnel_H3_EastStub", "hab_a": "H3", "hab_b": "", "x0": HAB_SPACING_X + ox, "x1": HAB_SPACING_X * 2.0 - ox},
	]:
		var tnd := get_node_or_null(String(tspec["name"])) as Node3D
		if tnd != null:
			var entry: Dictionary = tspec.duplicate()
			entry["node"] = tnd
			_block1_tunnels.append(entry)
	_apply_night_dimming()
	_update_hab_light_culling(true)
	_hydro_mgr = HydroLabManagerScript.new()
	add_child(_hydro_mgr)
	_bind_h2_produce_whiteboard_economy()
	var init_sol_v: Variant = mars_clock.get("sol") if mars_clock != null else 1
	_refresh_h1_safety_board(int(init_sol_v) if init_sol_v != null else 1)
	_build_hud_hint()
	_sanity_log()
	print("SiteBuilder: done. children=", get_child_count())
	call_deferred("_bake_static_shell")

func _build_hab_instance(
	hab_name: String,
	offset_x: float,
	has_west_tunnel: bool,
	has_east_tunnel: bool,
	offset_z: float = 0.0,
	rot_y: float = 0.0,
	empty_block2: bool = false
) -> Dictionary:
	var hab_root := Node3D.new()
	hab_root.name = hab_name.replace(" ", "_")
	hab_root.position = Vector3(offset_x, 0.0, offset_z)
	hab_root.rotation.y = rot_y
	add_child(hab_root)
	_cove_keys.clear()
	_bullnose_keys.clear()
	_cur_hab_doors.clear()
	_cur_hab_tag = hab_root.name
	_cur_empty_block2 = empty_block2
	_cur_furn_groups.clear()
	_print_csg = null

	if not empty_block2:
		_build_hab_shell(hab_root, hab_name, Vector3(24, 3.5, 11.5))
		var living_root := _build_h2_living(hab_root)
		_build_h2_roof(hab_root)
		var basement_root := _build_h2_basement(hab_root, has_west_tunnel, has_east_tunnel)
		if hab_root.name == "H2_PLAYER":
			_build_player_lab_fitout(basement_root)
			HabUtilitiesBuilder.build_h2_lab_fitouts(self, basement_root)
			_upgrade_h2_basement_hero_glbs(basement_root)
		elif hab_root.name == "H1":
			_build_h1_basement_fitout(basement_root)
			HabUtilitiesBuilder.build_h1_specialized_utilities(self, basement_root)
		elif hab_root.name == "H3":
			HabUtilitiesBuilder.build_h3_lab_fitouts(self, basement_root)
			_upgrade_h3_basement_hero_glbs(basement_root)
		HabUtilitiesBuilder.build_under_stair_mep(self, basement_root, _stair_dims())
		HabUtilitiesBuilder.build_bulk_storage(self, basement_root, hab_root.name == "H1", hab_root.name)
		if hab_root.name != "H1":
			HabUtilitiesBuilder.build_local_cdra_ahu(self, basement_root, Vector3(9.45, BASEMENT_Y + FLOOR_T * 0.5, 5.14), PI, "LocalCDRA_AHU")
		if hab_root.name == "H2_PLAYER":
			HabUtilitiesBuilder.build_h2_chx_dehumidifier(self, basement_root)
		_trim_csg_to_roof()
		_cut_csg_tunnel_portals(has_west_tunnel, has_east_tunnel)
		if _print_csg != null:
			_print_csgs.append(_print_csg)
		var stair_root := _build_stair_stack(hab_root)
		_build_interior_lights(hab_root)
		_batch_static_boxes(living_root)
		_batch_static_boxes(basement_root)
		_batch_static_boxes(stair_root)
		var shell_root := hab_root.get_node_or_null("ShellProps") as Node3D
		if shell_root != null:
			_batch_static_boxes(shell_root)
		_cur_empty_block2 = false
		_cur_furn_groups.clear()
		return {}

	# --- BLOCK 2 STAGED EMPTY CARBON-COPY HAB (H4 / H5 / H6) ---
	var bsmt_shell := Node3D.new()
	bsmt_shell.name = "BasementShell"
	hab_root.add_child(bsmt_shell)

	var liv_shell := Node3D.new()
	liv_shell.name = "LivingShell"
	hab_root.add_child(liv_shell)

	var roof_shell := Node3D.new()
	roof_shell.name = "RoofShell"
	hab_root.add_child(roof_shell)

	var furn_root := Node3D.new()
	furn_root.name = "FurnitureStages"
	hab_root.add_child(furn_root)
	var furn_nodes: Array[Node3D] = []
	for fkey: String in BLOCK2_FURNITURE_ORDER:
		var fn := Node3D.new()
		fn.name = "Furn_" + fkey
		furn_root.add_child(fn)
		_cur_furn_groups[fkey] = fn
		furn_nodes.append(fn)

	# 1. Basement stage CSG (y = -2.85 .. -0.13) + basement floor, walls, stairs, standard MEP & tunnel portals
	var bsmt_csg := CSGCombiner3D.new()
	bsmt_csg.name = "PrintShellCSG_Basement"
	bsmt_csg.use_collision = true
	bsmt_csg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	bsmt_shell.add_child(bsmt_csg)
	_print_csg = bsmt_csg
	var bsmt_props := Node3D.new()
	bsmt_props.name = "ShellProps_Basement"
	bsmt_shell.add_child(bsmt_props)
	var bsmt_y0 := BASEMENT_Y - 0.10
	var bsmt_h := (BASEMENT_CEIL_Y + 0.02) - bsmt_y0
	_printed_shell(bsmt_props, H2_X0, H2_X1, H2_Z0, H2_Z1, bsmt_y0, bsmt_h, PRINT, 0.0, true)
	_box(Vector3(26.5, 0.22, 14.0), CONCRETE_DARK, Vector3(0, -2.8, 0), bsmt_props)
	var bsmt_root := _build_h2_basement(bsmt_shell, has_west_tunnel, has_east_tunnel, hab_root.name, true)
	_cut_csg_tunnel_portals(has_west_tunnel, has_east_tunnel)
	_print_csgs.append(bsmt_csg)
	HabUtilitiesBuilder.build_under_stair_mep(self, bsmt_root, _stair_dims())
	HabUtilitiesBuilder.build_local_cdra_ahu(self, bsmt_root, Vector3(9.45, BASEMENT_Y + FLOOR_T * 0.5, 5.14), PI, "LocalCDRA_AHU")
	var b2_stair_root := _build_stair_stack(bsmt_shell)
	_build_empty_block2_basement_benches(_cur_furn_groups["basement_benches"] as Node3D)

	# 2. Living stage CSG (y = -0.15 .. +4.22, roof-trimmed, South-facing EVA Airlock opening cut)
	_cove_keys.clear()
	_bullnose_keys.clear()
	var liv_csg := CSGCombiner3D.new()
	liv_csg.name = "PrintShellCSG_Living"
	liv_csg.use_collision = true
	liv_csg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	liv_shell.add_child(liv_csg)
	_print_csg = liv_csg
	var liv_props := Node3D.new()
	liv_props.name = "ShellProps_Living"
	liv_shell.add_child(liv_props)
	var liv_y0 := BASEMENT_CEIL_Y
	var liv_h := (LIVING_Y + LIVING_WALL_H + ROOF_WALL_EXTRA_H) - liv_y0
	_printed_shell(liv_props, H2_X0, H2_X1, H2_Z0, H2_Z1, liv_y0, liv_h, PRINT, 3.6, true)
	var liv_root := _build_h2_living(liv_shell, hab_root.name, true)
	_trim_csg_to_roof()
	_print_csgs.append(liv_csg)

	# 3. Roof stage (12 sequential 2-bay curved CHAPEA vaulted roof panels ordered World West 0 -> World East 11)
	var roof_panels: Array[Node3D] = _build_h2_roof(roof_shell, true)

	# 4. Interior lights & Amb_* probes (default unpowered until Stage 5 pressurization!)
	_unpowered_habs[hab_root.name] = true
	_block2_roof_panel_counts[hab_root.name] = 0
	_build_interior_lights(hab_root, liv_shell, bsmt_shell, true)

	# 5. Batch static primitives per stage & per furniture group cleanly
	_batch_static_boxes(bsmt_props)
	_batch_static_boxes(bsmt_root)
	_batch_static_boxes(b2_stair_root)
	_batch_static_boxes(liv_props)
	_batch_static_boxes(liv_root)
	for fn: Node3D in furn_nodes:
		_batch_static_boxes(fn)

	var hab_record := {
		"name": hab_root.name,
		"hab_root": hab_root,
		"basement_shell": bsmt_shell,
		"living_shell": liv_shell,
		"roof_shell": roof_shell,
		"roof_panels": roof_panels,
		"furniture_nodes": furn_nodes,
		"airlock_ctrl": _cur_hab_doors.get("airlock", null),
		"up_lights_root": liv_shell.get_node_or_null("InteriorLightsUpstairs"),
		"dn_lights_root": bsmt_shell.get_node_or_null("InteriorLightsBasement"),
		"show_basement": false,
		"show_living": false,
		"show_roof": false,
		"roof_panels_installed": 0,
		"lights_powered": false,
		"installed_furniture_count": 0,
	}
	_cur_empty_block2 = false
	_cur_furn_groups.clear()
	return hab_record

func _mat(color: Color, rough: float = 0.9) -> StandardMaterial3D:
	var key := "%d_%d_%d_%d_%d" % [
		roundi(color.r * 255.0),
		roundi(color.g * 255.0),
		roundi(color.b * 255.0),
		roundi(color.a * 255.0),
		roundi(rough * 100.0),
	]
	if _std_mats.has(key):
		return _std_mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	if color.a < 0.99:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_std_mats[key] = m
	return m

func _ensure_tunnel_brick_mat(z_c: float = 0.0) -> Material:
	var key := roundi(z_c * 100.0)
	if _tunnel_brick_mats.has(key):
		return _tunnel_brick_mats[key] as Material
	var sm := ShaderMaterial.new()
	sm.shader = TunnelBrickShader
	sm.set_shader_parameter("y_center", TUNNEL_Y_C)
	sm.set_shader_parameter("z_center", z_c)
	sm.set_shader_parameter("tunnel_radius", TUNNEL_R_IN)
	_tunnel_brick_mats[key] = sm
	if key == 0:
		_tunnel_brick_mat = sm
	return sm

func _ensure_print_mat() -> Material:
	if _print_mat == null:
		var sm := ShaderMaterial.new()
		sm.shader = LavacreteShader
		sm.set_shader_parameter("roof_mode", 0)
		sm.set_shader_parameter("base_color", Color(0.58, 0.41, 0.31))
		sm.set_shader_parameter("dust_color", Color(0.45, 0.30, 0.22))
		sm.set_shader_parameter("groove_color", Color(0.28, 0.18, 0.13))
		sm.set_shader_parameter("layer_height", 0.045)
		sm.set_shader_parameter("pom_depth", 0.022)
		sm.set_shader_parameter("bead_depth", 0.92)
		sm.set_shader_parameter("grain_strength", 0.22)
		sm.set_shader_parameter("ao_strength", 0.72)
		sm.set_shader_parameter("roughness_base", 0.91)
		_print_mat = sm
	return _print_mat

func _ensure_roof_print_mat() -> Material:
	if _roof_print_mat == null:
		var sm := ShaderMaterial.new()
		sm.shader = LavacreteShader
		sm.set_shader_parameter("roof_mode", 1)
		# Slightly lighter warm lavacrete so vaulted ceiling reflects localized cabin light gracefully
		sm.set_shader_parameter("base_color", Color(0.62, 0.46, 0.36))
		sm.set_shader_parameter("dust_color", Color(0.50, 0.35, 0.27))
		sm.set_shader_parameter("groove_color", Color(0.30, 0.20, 0.15))
		sm.set_shader_parameter("layer_height", 0.045)
		sm.set_shader_parameter("pom_depth", 0.018)
		sm.set_shader_parameter("bead_depth", 0.78)
		sm.set_shader_parameter("grain_strength", 0.20)
		sm.set_shader_parameter("ao_strength", 0.62)
		sm.set_shader_parameter("roughness_base", 0.90)
		_roof_print_mat = sm
	return _roof_print_mat

func _ensure_floor_mat(color: Color, style: int) -> Material:
	var key := "%d_%d_%d_%d" % [style, roundi(color.r * 255.0), roundi(color.g * 255.0), roundi(color.b * 255.0)]
	if _floor_mats.has(key):
		return _floor_mats[key]
	var sm := ShaderMaterial.new()
	sm.shader = HabFloorShader
	sm.set_shader_parameter("floor_style", style)
	sm.set_shader_parameter("base_color", color)
	if style == 0:
		# CHAPEA raised-access UFAD modular concrete tiles (60 cm)
		sm.set_shader_parameter("grout_color", color.darkened(0.56))
		sm.set_shader_parameter("tile_size", 0.60)
		sm.set_shader_parameter("seam_width", 0.011)
		sm.set_shader_parameter("roughness_base", 0.68)
		sm.set_shader_parameter("tile_variation", 0.075)
		sm.set_shader_parameter("bevel_strength", 0.22)
	elif style == 1:
		# Wet-room ceramic/slate tiles (30 cm) for hygiene pods
		sm.set_shader_parameter("grout_color", Color(0.28, 0.30, 0.33))
		sm.set_shader_parameter("tile_size", 0.30)
		sm.set_shader_parameter("seam_width", 0.008)
		sm.set_shader_parameter("roughness_base", 0.50)
		sm.set_shader_parameter("tile_variation", 0.055)
		sm.set_shader_parameter("bevel_strength", 0.18)
	elif style == 3:
		# Cheap ISRU inter-floor deck: precast basalt-fiber-reinforced concrete floor planks
		# topped with a smooth sealed mineral screed (ribbed precast basalt soffit underneath)
		sm.set_shader_parameter("floor_style", 3)
		sm.set_shader_parameter("grout_color", color.darkened(0.50))
		sm.set_shader_parameter("tile_size", 0.60)
		sm.set_shader_parameter("seam_width", 0.009)
		sm.set_shader_parameter("roughness_base", 0.64)
		sm.set_shader_parameter("tile_variation", 0.055)
		sm.set_shader_parameter("bevel_strength", 0.18)
	elif style == 4:
		# Crew berths: pressed plant-fiber / cork-composite acoustic mats (cheap agronomy byproduct)
		sm.set_shader_parameter("floor_style", 4)
		sm.set_shader_parameter("grout_color", color.darkened(0.42))
		sm.set_shader_parameter("tile_size", 0.60)
		sm.set_shader_parameter("seam_width", 0.007)
		sm.set_shader_parameter("roughness_base", 0.86)
		sm.set_shader_parameter("tile_variation", 0.05)
		sm.set_shader_parameter("bevel_strength", 0.12)
	else:
		# Industrial sealed basalt-concrete / cleanroom epoxy deck (basement)
		sm.set_shader_parameter("grout_color", color.darkened(0.54))
		sm.set_shader_parameter("tile_size", 1.10)
		sm.set_shader_parameter("seam_width", 0.010)
		sm.set_shader_parameter("roughness_base", 0.54)
		sm.set_shader_parameter("tile_variation", 0.055)
		sm.set_shader_parameter("bevel_strength", 0.16)
	_floor_mats[key] = sm
	return sm

func _csg_box(size: Vector3, pos: Vector3, rot_y: float = 0.0) -> void:
	if _print_csg == null:
		return
	var b := CSGBox3D.new()
	b.size = size
	b.position = pos
	b.rotation.y = rot_y
	b.material = _ensure_print_mat()
	_print_csg.add_child(b)

func _csg_cove(
	ix: float, iz: float, y0: float, h: float, dir_x: float, dir_z: float, r: float = PART_R
) -> void:
	## ADD (R×R square − quarter-cylinder) into a reentrant corner.
	## Anchor flange embeds 0.01 m inside the walls so CSG never leaves a coplanar seam.
	if _print_csg == null or h < 0.05 or r < 0.05:
		return
	var key := "%d_%d_%d_%d_%d_%d" % [
		roundi(ix * 100.0),
		roundi(iz * 100.0),
		roundi(y0 * 100.0),
		roundi(h * 100.0),
		int(signf(dir_x)),
		int(signf(dir_z)),
	]
	if _cove_keys.has(key):
		return
	_cove_keys[key] = true
	var mat := _ensure_print_mat()
	var eps := 0.01
	var nest := CSGCombiner3D.new()
	nest.operation = CSGShape3D.OPERATION_UNION
	var box := CSGBox3D.new()
	box.size = Vector3(r + eps, h, r + eps)
	box.position = Vector3(
		ix + dir_x * (r - eps) * 0.5,
		y0 + h * 0.5,
		iz + dir_z * (r - eps) * 0.5
	)
	box.material = mat
	nest.add_child(box)
	var cyl := CSGCylinder3D.new()
	cyl.operation = CSGShape3D.OPERATION_SUBTRACTION
	cyl.radius = r
	cyl.height = h + 0.04
	cyl.sides = 24
	cyl.position = Vector3(ix + dir_x * r, y0 + h * 0.5, iz + dir_z * r)
	cyl.material = mat
	nest.add_child(cyl)
	_print_csg.add_child(nest)

func _csg_bullnose(cx: float, cz: float, y0: float, h: float, r: float = PART_R) -> void:
	## Convex free end / outer L — flush with wall faces when walls end at (cx, cz) and r = WALL_T/2
	if _print_csg == null or h < 0.05 or r < 0.05:
		return
	var key := "%d_%d_%d_%d" % [
		roundi(cx * 100.0),
		roundi(cz * 100.0),
		roundi(y0 * 100.0),
		roundi(h * 100.0),
	]
	if _bullnose_keys.has(key):
		return
	_bullnose_keys[key] = true
	var c := CSGCylinder3D.new()
	c.radius = r
	c.height = h
	c.sides = 24
	c.position = Vector3(cx, y0 + h * 0.5, cz)
	c.material = _ensure_print_mat()
	_print_csg.add_child(c)

func _fillet_room_corners(
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	y0: float,
	h: float,
	part_x0: bool,
	part_x1: bool,
	part_z0: bool,
	part_z1: bool
) -> void:
	## Inside coves only. No outer bullnose here — that grooved T far-faces (divots).
	## T both-sides → _csg_t_into_*; free ends → _csg_bullnose at jambs; shell outers → bullnose.
	var t2 := WALL_T * 0.5
	var ix0 := (x0 + t2) if part_x0 else x0
	var ix1 := (x1 - t2) if part_x1 else x1
	var iz0 := (z0 + t2) if part_z0 else z0
	var iz1 := (z1 - t2) if part_z1 else z1
	_csg_cove(ix0, iz0, y0, h, 1.0, 1.0)
	_csg_cove(ix1, iz0, y0, h, -1.0, 1.0)
	_csg_cove(ix0, iz1, y0, h, 1.0, -1.0)
	_csg_cove(ix1, iz1, y0, h, -1.0, -1.0)

func _csg_t_into_z(stem_x: float, cross_z: float, y0: float, h: float, stem_from_minus_z: bool) -> void:
	## Stem centerline X=stem_x butts into crossbar centerline z=cross_z.
	## BOTH reentrants get □−¼cyl coves on the stem side; far face of crossbar stays flat.
	var t2 := WALL_T * 0.5
	# Inner tip = intersection of crossbar face (toward stem) and stem side faces
	var iz := (cross_z - t2) if stem_from_minus_z else (cross_z + t2)
	var dir_z := -1.0 if stem_from_minus_z else 1.0
	_csg_cove(stem_x - t2, iz, y0, h, -1.0, dir_z)
	_csg_cove(stem_x + t2, iz, y0, h, 1.0, dir_z)

func _csg_t_into_x(stem_z: float, cross_x: float, y0: float, h: float, stem_from_minus_x: bool) -> void:
	## Stem centerline Z=stem_z butts into crossbar centerline x=cross_x. BOTH reentrants.
	var t2 := WALL_T * 0.5
	var ix := (cross_x - t2) if stem_from_minus_x else (cross_x + t2)
	var dir_x := -1.0 if stem_from_minus_x else 1.0
	_csg_cove(ix, stem_z - t2, y0, h, dir_x, -1.0)
	_csg_cove(ix, stem_z + t2, y0, h, dir_x, 1.0)

func _csg_outer_l(cx: float, cz: float, y0: float, h: float) -> void:
	## Free outer L / hallway mouth — convex bullnose at wall-centerline junction.
	_csg_bullnose(cx, cz, y0, h)

func _box(
	size: Vector3,
	color: Color,
	pos: Vector3,
	parent: Node3D = self,
	alpha: float = 1.0,
	collide: bool = true
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	var c := color
	c.a = alpha
	mi.material_override = _mat(c)
	mi.position = pos
	parent.add_child(mi)
	if collide:
		var body := StaticBody3D.new()
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		col.shape = shape
		body.add_child(col)
		mi.add_child(body)
	return mi

func _prop_box(
	size: Vector3,
	color: Color,
	pos: Vector3,
	parent: Node3D,
	rough: float = 0.78,
	collide: bool = false,
	shadow: bool = true,
	rot_y: float = 0.0
) -> MeshInstance3D:
	## Static furniture / architectural detail box using pooled materials (auto-batched per hab)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = _mat(color, rough)
	mi.position = pos
	if absf(rot_y) > 0.0001:
		mi.rotation.y = rot_y
	if not shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	if collide:
		var body := StaticBody3D.new()
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		col.shape = shape
		body.add_child(col)
		mi.add_child(body)
	return mi

func _emissive_mat(albedo: Color, emission: Color, energy: float) -> StandardMaterial3D:
	var key := "%d_%d_%d_%d_%d_%d_%d" % [
		roundi(albedo.r * 255.0),
		roundi(albedo.g * 255.0),
		roundi(albedo.b * 255.0),
		roundi(emission.r * 255.0),
		roundi(emission.g * 255.0),
		roundi(emission.b * 255.0),
		roundi(energy * 100.0)
	]
	if not _emissive_mats.has(key):
		var m := StandardMaterial3D.new()
		m.albedo_color = albedo
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = energy
		m.roughness = 0.22
		_emissive_mats[key] = m
	return _emissive_mats[key]

func _emissive_box(
	size: Vector3,
	albedo: Color,
	emission: Color,
	energy: float,
	pos: Vector3,
	parent: Node3D,
	rot_y: float = 0.0
) -> MeshInstance3D:
	## Non-shadow-casting glowing indicator strip or display screen (pooled materials for static batching)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = _emissive_mat(albedo, emission, energy)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mi.position = pos
	if absf(rot_y) > 0.0001:
		mi.rotation.y = rot_y
	parent.add_child(mi)
	return mi

func _make_pbr_tex_set(kind: String) -> Dictionary:
	## Fast startup-cached procedural seamless PBR albedo + bump->normal textures so every material reads unmistakably
	if _pbr_tex_sets.has(kind):
		return _pbr_tex_sets[kind]
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var noise := FastNoiseLite.new()
	noise.seed = kind.hash() & 0x7fffffff
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 0.08
	match kind:
		"wood":
			sz = 128
			alb = Image.create(sz, sz, false, Image.FORMAT_RGBA8)
			bmp = Image.create(sz, sz, false, Image.FORMAT_L8)
			noise.frequency = 0.035
			noise.fractal_octaves = 2
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					# Smooth longitudinal walnut grain: stretched 5:1 along X with gentle cathedral bands
					var nv := nimg.get_pixel((x / 4) % sz, y).r
					var fine := nimg.get_pixel(x, (y * 3) % sz).r
					var band := 0.5 + 0.5 * sin((float(y) / float(sz) * 7.0 + nv * 1.45) * TAU)
					var streak := 0.92 + 0.08 * sin(float(y) * TAU / 3.0 + fine * 1.2)
					var v := clampf((0.80 + 0.15 * band + 0.05 * nv) * streak, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v * 0.96, v * 0.91, 1.0))
					var bv := clampf(0.45 + 0.30 * band + 0.25 * fine, 0.0, 1.0)
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
		"powdercoat":
			noise.frequency = 0.28
			noise.fractal_octaves = 2
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var nv := nimg.get_pixel(x, y).r
					var speck := 0.92 + 0.14 * nv
					alb.set_pixel(x, y, Color(speck, speck, speck, 1.0))
					bmp.set_pixel(x, y, Color(nv, nv, nv, 1.0))
		"brushed_steel", "brushed_brass":
			noise.frequency = 0.20
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				var row_n := nimg.get_pixel(0, y).r
				for x in range(sz):
					var streak := 0.84 + 0.20 * row_n + 0.08 * nimg.get_pixel((x >> 2) % sz, y).r
					var v := clampf(streak, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					var bv := clampf(0.35 + 0.55 * row_n, 0.0, 1.0)
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
		"linen":
			for y in range(sz):
				for x in range(sz):
					var gx := sin(float(x) * TAU / 4.0)
					var gy := sin(float(y) * TAU / 4.0)
					var over := 1.0 if ((x >> 2) + (y >> 2)) % 2 == 0 else -1.0
					var weave := 0.5 + 0.26 * (gx if over > 0.0 else gy) + 0.12 * (gy if over > 0.0 else gx)
					var v := clampf(0.84 + 0.16 * weave, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v * 0.99, v * 0.97, 1.0))
					bmp.set_pixel(x, y, Color(weave, weave, weave, 1.0))
		"duvet":
			sz = 128
			alb = Image.create(sz, sz, false, Image.FORMAT_RGBA8)
			bmp = Image.create(sz, sz, false, Image.FORMAT_L8)
			noise.frequency = 0.07
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var u := float(x) / float(sz)
					var w := float(y) / float(sz)
					# Diamond quilted stitching + subtle cotton twill + soft fold variation
					var d1 := absf(sin((u + w) * PI * 3.0))
					var d2 := absf(sin((u - w) * PI * 3.0))
					var puff := pow(minf(d1, d2), 0.35)
					var twill := 0.94 + 0.06 * sin(float(x + y) * TAU / 5.0)
					var nv := nimg.get_pixel(x, y).r
					var v := clampf((0.76 + 0.18 * puff + 0.06 * nv) * twill, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					var bv := clampf(0.15 + 0.72 * puff + 0.13 * nv, 0.0, 1.0)
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
		"knit":
			for y in range(sz):
				for x in range(sz):
					# Chunky V-stitch knitted wool rib pattern
					var rib := 0.5 + 0.5 * sin(float(x) * TAU / 8.0)
					var chevron := 0.5 + 0.5 * sin((float(y) + absf(float((x % 8) - 4)) * 1.4) * TAU / 6.0)
					var h := clampf(0.28 + 0.42 * rib + 0.30 * chevron, 0.0, 1.0)
					var v := clampf(0.74 + 0.26 * h, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					bmp.set_pixel(x, y, Color(h, h, h, 1.0))
		"woven_rug":
			noise.frequency = 0.24
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var nv := nimg.get_pixel(x, y).r
					var cord := 0.5 + 0.5 * sin(float(y) * TAU / 6.0 + float((x >> 2) % 2) * 1.6)
					var fleck := 0.82 + 0.26 * nv
					var v := clampf((0.72 + 0.24 * cord) * fleck, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v * 0.98, v * 0.95, 1.0))
					var bv := clampf(0.25 + 0.55 * cord + 0.20 * nv, 0.0, 1.0)
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
		"book_cloth":
			noise.frequency = 0.30
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var nv := nimg.get_pixel(x, y).r
					var cross := 0.5 + 0.25 * sin(float(x) * TAU / 3.0) + 0.25 * sin(float(y) * TAU / 3.0)
					var v := clampf(0.78 + 0.16 * cross + 0.10 * nv, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					var bv := clampf(0.35 + 0.40 * cross + 0.25 * nv, 0.0, 1.0)
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
		"paper_pages":
			noise.frequency = 0.25
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var nv := nimg.get_pixel(x, y).r
					var sheet := 0.5 + 0.5 * sin(float(x) * TAU / 2.5 + nv * 1.4)
					var sheet_y := 0.5 + 0.5 * sin(float(y) * TAU / 2.5 + nv * 1.4)
					var line := minf(sheet, sheet_y)
					var v := clampf(0.76 + 0.22 * line + 0.04 * nv, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v * 0.97, v * 0.90, 1.0))
					bmp.set_pixel(x, y, Color(line, line, line, 1.0))
		"ceramic":
			noise.frequency = 0.26
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var nv := nimg.get_pixel(x, y).r
					var ring := 0.5 + 0.5 * sin(float(y) * TAU / 10.0)
					var speck := 0.72 if nv > 0.86 else 1.0
					var v := clampf((0.92 + 0.06 * ring) * speck, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					var bv := clampf(0.42 + 0.36 * ring + 0.22 * nv, 0.0, 1.0)
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
		"leather":
			noise.noise_type = FastNoiseLite.TYPE_CELLULAR
			noise.frequency = 0.28
			var nimg := noise.get_seamless_image(sz, sz)
			for y in range(sz):
				for x in range(sz):
					var nv := nimg.get_pixel(x, y).r
					var v := clampf(0.84 + 0.16 * nv, 0.0, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					bmp.set_pixel(x, y, Color(nv, nv, nv, 1.0))
		"mesh_chair":
			for y in range(sz):
				for x in range(sz):
					var fx := (x % 4)
					var fy := ((y + (2 if (x >> 2) % 2 == 1 else 0)) % 4)
					var is_hole := (fx == 1 or fx == 2) and (fy == 1 or fy == 2)
					var v := 0.42 if is_hole else 0.94
					var bv := 0.12 if is_hole else 0.88
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(2.2)
	bmp.generate_mipmaps()
	var res := {
		"albedo": ImageTexture.create_from_image(alb),
		"normal": ImageTexture.create_from_image(bmp),
	}
	_pbr_tex_sets[kind] = res
	return res

func _pbr_mat(kind: String, tint: Color = Color.WHITE) -> StandardMaterial3D:
	## Pooled triplanar PBR material with procedural albedo + normal map (auto-batches per unique kind+tint)
	var key := "%s_%d_%d_%d" % [kind, roundi(tint.r * 255.0), roundi(tint.g * 255.0), roundi(tint.b * 255.0)]
	if _pbr_mats.has(key):
		return _pbr_mats[key]
	var tex := _make_pbr_tex_set(kind)
	var m := StandardMaterial3D.new()
	m.albedo_color = tint
	m.albedo_texture = tex["albedo"]
	m.normal_enabled = true
	m.normal_texture = tex["normal"]
	m.uv1_triplanar = true
	m.uv1_triplanar_sharpness = 4.0
	match kind:
		"wood":
			m.uv1_scale = Vector3(0.8, 1.8, 1.8)
			m.roughness = 0.44
			m.metallic = 0.0
			m.normal_scale = 0.20
		"powdercoat":
			m.uv1_scale = Vector3(16.0, 16.0, 16.0)
			m.roughness = 0.44
			m.metallic = 0.34
			m.normal_scale = 0.11
		"brushed_steel":
			m.uv1_scale = Vector3(7.0, 7.0, 7.0)
			m.roughness = 0.25
			m.metallic = 0.88
			m.normal_scale = 0.24
		"brushed_brass":
			m.uv1_scale = Vector3(7.0, 7.0, 7.0)
			m.roughness = 0.26
			m.metallic = 0.90
			m.normal_scale = 0.22
		"linen":
			m.uv1_scale = Vector3(7.5, 7.5, 7.5)
			m.roughness = 0.91
			m.metallic = 0.0
			m.normal_scale = 0.42
		"duvet":
			m.uv1_scale = Vector3(1.8, 1.8, 1.8)
			m.roughness = 0.93
			m.metallic = 0.0
			m.normal_scale = 0.65
		"knit":
			m.uv1_scale = Vector3(6.5, 6.5, 6.5)
			m.roughness = 0.96
			m.metallic = 0.0
			m.normal_scale = 0.72
		"woven_rug":
			m.uv1_scale = Vector3(4.2, 4.2, 4.2)
			m.roughness = 0.96
			m.metallic = 0.0
			m.normal_scale = 0.68
		"book_cloth":
			m.uv1_scale = Vector3(9.0, 9.0, 9.0)
			m.roughness = 0.80
			m.metallic = 0.0
			m.normal_scale = 0.42
		"paper_pages":
			m.uv1_scale = Vector3(11.0, 11.0, 11.0)
			m.roughness = 0.92
			m.metallic = 0.0
			m.normal_scale = 0.42
		"ceramic":
			m.uv1_scale = Vector3(6.0, 6.0, 6.0)
			m.roughness = 0.16
			m.metallic = 0.05
			m.normal_scale = 0.12
		"leather":
			m.uv1_scale = Vector3(9.5, 9.5, 9.5)
			m.roughness = 0.60
			m.metallic = 0.0
			m.normal_scale = 0.34
		"mesh_chair":
			m.uv1_scale = Vector3(12.0, 12.0, 12.0)
			m.roughness = 0.78
			m.metallic = 0.04
			m.normal_scale = 0.56
	_pbr_mats[key] = m
	return m

func _spow(v: float, e: float) -> float:
	return signf(v) * pow(maxf(absf(v), 1e-6), e)

func _mesh_superellipsoid(
	size: Vector3,
	e1: float,
	e2: float,
	flat_bottom: bool = false,
	segs_u: int = 16,
	segs_v: int = 10
) -> ArrayMesh:
	## Watertight sculpted rounded-cushion / pillow / dome ArrayMesh cached by shape key
	var key := "se_%.3f_%.3f_%.3f_%.2f_%.2f_%d_%d_%d" % [size.x, size.y, size.z, e1, e2, 1 if flat_bottom else 0, segs_u, segs_v]
	if _mesh_cache.has(key):
		return _mesh_cache[key]
	var hx := size.x * 0.5
	var hy := size.y * 0.5
	var hz := size.z * 0.5
	var rings: Array = []
	for iv in range(segs_v + 1):
		var t := float(iv) / float(segs_v)
		var phi := lerpf(-PI * 0.5, PI * 0.5, t)
		var cphi := cos(phi)
		var sphi := sin(phi)
		var y := hy * _spow(sphi, e1)
		if flat_bottom and y < 0.0:
			y = -hy * 0.15 * (1.0 - pow(maxf(absf(cphi), 0.0), 0.5))
		var r_xz := 0.0 if (iv == 0 or iv == segs_v) else pow(maxf(absf(cphi), 0.0), e1)
		var ring: Array[Vector3] = []
		for iu in range(segs_u + 1):
			var th := float(iu) / float(segs_u) * TAU
			var x := hx * r_xz * _spow(cos(th), e2)
			var z := hz * r_xz * _spow(sin(th), e2)
			ring.append(Vector3(x, y, z))
		rings.append(ring)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	for iv in range(segs_v):
		var r0: Array[Vector3] = rings[iv]
		var r1: Array[Vector3] = rings[iv + 1]
		var v0 := float(iv) / float(segs_v)
		var v1 := float(iv + 1) / float(segs_v)
		for iu in range(segs_u):
			var u0 := float(iu) / float(segs_u)
			var u1 := float(iu + 1) / float(segs_u)
			var p00 := r0[iu]
			var p10 := r0[iu + 1]
			var p11 := r1[iu + 1]
			var p01 := r1[iu]
			# Clockwise front-face winding in Godot right-handed coordinates -> outward normals
			# Skip degenerate pole triangles so top and bottom caps close watertightly
			if iv < segs_v - 1:
				st.set_uv(Vector2(u0, v0)); st.add_vertex(p00)
				st.set_uv(Vector2(u1, v1)); st.add_vertex(p11)
				st.set_uv(Vector2(u0, v1)); st.add_vertex(p01)
			if iv > 0:
				st.set_uv(Vector2(u0, v0)); st.add_vertex(p00)
				st.set_uv(Vector2(u1, v0)); st.add_vertex(p10)
				st.set_uv(Vector2(u1, v1)); st.add_vertex(p11)
	st.generate_normals()
	var mesh := st.commit()
	_mesh_cache[key] = mesh
	return mesh

func _prop_mesh(
	mesh: Mesh,
	mat: Material,
	pos: Vector3,
	parent: Node3D,
	rot: Vector3 = Vector3.ZERO,
	shadow: bool = true,
	collide_size: Vector3 = Vector3.ZERO
) -> MeshInstance3D:
	## Static textured sculpted/curved prop mesh (auto-batched per hab)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	if rot != Vector3.ZERO:
		mi.rotation = rot
	if not shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	if collide_size != Vector3.ZERO:
		var body := StaticBody3D.new()
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = collide_size
		col.shape = shape
		body.add_child(col)
		mi.add_child(body)
	return mi

func _prop_pbr_box(
	size: Vector3,
	mat: Material,
	pos: Vector3,
	parent: Node3D,
	collide: bool = false,
	shadow: bool = true,
	rot: Vector3 = Vector3.ZERO
) -> MeshInstance3D:
	## Textured static rectilinear panel (used only for genuinely flat architectural cabinetry)
	var key := "box_%.3f_%.3f_%.3f" % [size.x, size.y, size.z]
	var bm: BoxMesh
	if _mesh_cache.has(key):
		bm = _mesh_cache[key]
	else:
		bm = BoxMesh.new()
		bm.size = size
		_mesh_cache[key] = bm
	return _prop_mesh(bm, mat, pos, parent, rot, shadow, size if collide else Vector3.ZERO)

func _prop_cyl(
	r_top: float,
	r_bot: float,
	h: float,
	mat: Material,
	pos: Vector3,
	parent: Node3D,
	rot: Vector3 = Vector3.ZERO,
	shadow: bool = true,
	segs: int = 16
) -> MeshInstance3D:
	## Cached cylindrical / tapered conical prop mesh (auto-batched per hab)
	var key := "cyl_%.4f_%.4f_%.4f_%d" % [r_top, r_bot, h, segs]
	var cm: CylinderMesh
	if _mesh_cache.has(key):
		cm = _mesh_cache[key]
	else:
		cm = CylinderMesh.new()
		cm.top_radius = r_top
		cm.bottom_radius = r_bot
		cm.height = h
		cm.radial_segments = segs
		cm.rings = 1
		_mesh_cache[key] = cm
	return _prop_mesh(cm, mat, pos, parent, rot, shadow)

func _add_bar_handle(
	parent: Node3D,
	pos: Vector3,
	length: float,
	axis: String,
	out_dir: Vector3,
	mat: Material,
	radius: float = 0.0075
) -> void:
	## Real cylindrical brushed-metal cabinet pull bar with twin cylindrical standoff posts
	var standoff := 0.018
	var bar_pos := pos + out_dir * standoff
	var bar_rot := Vector3.ZERO
	var off_vec := Vector3.ZERO
	if axis == "x":
		bar_rot = Vector3(0.0, 0.0, PI * 0.5)
		off_vec = Vector3(length * 0.36, 0.0, 0.0)
	elif axis == "z":
		bar_rot = Vector3(PI * 0.5, 0.0, 0.0)
		off_vec = Vector3(0.0, 0.0, length * 0.36)
	else:
		off_vec = Vector3(0.0, length * 0.36, 0.0)
	_prop_cyl(radius, radius, length, mat, bar_pos, parent, bar_rot, false, 10)
	var post_rot := Vector3(PI * 0.5, 0.0, 0.0) if absf(out_dir.z) > 0.5 else Vector3(0.0, 0.0, PI * 0.5)
	for s: float in [-1.0, 1.0]:
		_prop_cyl(radius * 0.72, radius * 0.72, standoff, mat, pos + off_vec * s + out_dir * (standoff * 0.5), parent, post_rot, false, 8)

func _add_ceramic_mug(parent: Node3D, base_pos: Vector3, glaze_col: Color, handle_dir: float, has_coffee: bool) -> void:
	## Hero hollow ceramic mug GLB (single-shell revolution, zero Z-fighting!) via shared GlbAssetCache.
	## Tints only a lightweight shallow-duplicated StandardMaterial3D so mesh & texture RIDs stay 100% shared.
	var rot_y := 0.0 if handle_dir >= 0.0 else PI
	var mug := _mount_drinkware_glb(parent, DRINK_GLB_CERAMIC_MUG, base_pos, rot_y, has_coffee, "MugBody", glaze_col)
	if mug != null:
		return
	var mug_m := _pbr_mat("ceramic", glaze_col)
	_prop_cyl(0.039, 0.036, 0.094, mug_m, base_pos + Vector3(0.0, 0.047, 0.0), parent, Vector3.ZERO, false, 16)

func _add_pen_cup(parent: Node3D, base_pos: Vector3) -> void:
	## Cylindrical brushed-steel desk organizer cup with angled cylindrical pens inside
	var cup_m := _pbr_mat("powdercoat", Color(0.28, 0.30, 0.34))
	var rim_m := _pbr_mat("brushed_steel", Color(0.74, 0.76, 0.79))
	var h := 0.096
	var r := 0.036
	_prop_cyl(r, r * 0.94, h, cup_m, base_pos + Vector3(0.0, h * 0.5, 0.0), parent, Vector3.ZERO, false, 16)
	_prop_cyl(r * 1.02, r * 1.02, 0.007, rim_m, base_pos + Vector3(0.0, h - 0.003, 0.0), parent, Vector3.ZERO, false, 16)
	_prop_cyl(r * 0.84, r * 0.84, 0.004, _mat(Color(0.08, 0.09, 0.10), 0.95), base_pos + Vector3(0.0, h - 0.001, 0.0), parent, Vector3.ZERO, false, 14)
	# 4 slim angled cylindrical pens + metallic click tips
	var pens := [
		[Vector3(-0.012, 0.078, -0.006), Vector3(0.16, 0.0, 0.22), Color(0.76, 0.24, 0.20)],
		[Vector3(0.013, 0.082, 0.008), Vector3(-0.14, 0.0, -0.18), Color(0.22, 0.44, 0.70)],
		[Vector3(0.002, 0.075, -0.012), Vector3(-0.18, 0.0, 0.08), Color(0.84, 0.66, 0.24)],
		[Vector3(-0.006, 0.080, 0.011), Vector3(0.15, 0.0, -0.12), Color(0.20, 0.22, 0.25)],
	]
	for p in pens:
		_prop_cyl(0.0042, 0.0042, 0.135, _pbr_mat("ceramic", p[2]), base_pos + p[0], parent, p[1], false, 8)

func _add_wall_plaque(
	parent: Node3D,
	pos: Vector3,
	facing_yaw: float,
	code: String,
	title: String,
	accent: Color = Color(0.62, 0.42, 0.30)
) -> void:
	## Realistic flush-mounted matte anodized aluminum/slate room plaque beside a discrete room door.
	## Local +Z faces outward from the wall into the corridor.
	var root := Node3D.new()
	root.name = "Plaque_" + title.replace(" ", "_")
	root.position = pos
	root.rotation.y = facing_yaw
	parent.add_child(root)

	var pw := 0.25
	var ph := 0.088
	var pt := 0.008
	var plate_m := _pbr_mat("powdercoat", Color(0.16, 0.18, 0.21))
	var trim_m := _pbr_mat("brushed_steel", Color(0.58, 0.61, 0.65))
	var acc_m := _pbr_mat("powdercoat", accent)

	# Outer machined aluminum bevel backing + inset matte anodized slate face
	_prop_pbr_box(Vector3(pw + 0.010, ph + 0.010, 0.004), trim_m, Vector3(0.0, 0.0, 0.002), root, false, false)
	_prop_pbr_box(Vector3(pw, ph, pt), plate_m, Vector3(0.0, 0.0, pt * 0.5 + 0.002), root, false, false)
	# Subtle left-edge zone accent inlay + 4 flush corner fasteners
	_prop_pbr_box(Vector3(0.006, ph - 0.016, 0.002), acc_m, Vector3(-pw * 0.5 + 0.012, 0.0, pt + 0.0025), root, false, false)
	for sx: float in [-1.0, 1.0]:
		for sy: float in [-1.0, 1.0]:
			_prop_cyl(0.0026, 0.0026, 0.002, trim_m, Vector3(sx * (pw * 0.5 - 0.011), sy * (ph * 0.5 - 0.011), pt + 0.0025), root, Vector3(PI * 0.5, 0.0, 0.0), false, 8)

	# Subtle crisp laser-etched room code (small upper line) + room title (main line), strictly flat on plate
	var code_lbl := Label3D.new()
	code_lbl.text = code
	code_lbl.font_size = 16
	code_lbl.pixel_size = 0.00070
	code_lbl.modulate = Color(0.66, 0.70, 0.74)
	code_lbl.outline_size = 0
	code_lbl.shaded = true
	code_lbl.double_sided = false
	code_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	code_lbl.position = Vector3(0.006, 0.019, pt + 0.0032)
	root.add_child(code_lbl)

	var title_lbl := Label3D.new()
	title_lbl.text = title
	title_lbl.font_size = 24
	title_lbl.pixel_size = 0.00080
	title_lbl.modulate = Color(0.88, 0.90, 0.92)
	title_lbl.outline_size = 0
	title_lbl.shaded = true
	title_lbl.double_sided = false
	title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_lbl.position = Vector3(0.006, -0.012, pt + 0.0032)
	root.add_child(title_lbl)

func _build_ground() -> void:
	# Horizon-spanning Arcadia Planitia terrain, flat graded outpost pad with exact H1/H2/H3
	# basement cutouts, walkable near collision, and instanced fractured basalt rock fields.
	var g_root := Node3D.new()
	g_root.name = "MarsGround"
	add_child(g_root)
	_mars_ground_root = g_root

	if _mars_ground_mat == null:
		_mars_ground_mat = ShaderMaterial.new()
		_mars_ground_mat.shader = MarsRegolithShader

	MarsLandscapeBuilder.build_landscape(g_root, _mars_ground_mat)

	# Primary Mars sun (4-split CSM, 180 m range) + soft shadow-casting Mars sky-dome bounce fills
	# (single-pass SHADOW_ORTHOGONAL, 100 m pad range -> saves 6 full directional shadow passes every frame!).
	# Grouped under ExteriorDirectionalLights so underground basements/tunnels pay 0 directional shadow draw calls.
	_ext_dir_lights = Node3D.new()
	_ext_dir_lights.name = "ExteriorDirectionalLights"
	add_child(_ext_dir_lights)

	var sun := DirectionalLight3D.new()
	sun.name = "MarsSun"
	sun.rotation_degrees = Vector3(-48, 28, 0)
	sun.light_color = Color(1.0, 0.94, 0.86)
	sun.light_energy = 1.42
	sun.light_indirect_energy = 0.0
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_split_1 = 0.08
	sun.directional_shadow_split_2 = 0.22
	sun.directional_shadow_split_3 = 0.50
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_max_distance = 180.0
	sun.directional_shadow_fade_start = 0.82
	sun.directional_shadow_pancake_size = 32.0
	sun.shadow_bias = 0.015
	sun.shadow_normal_bias = 0.06
	sun.shadow_blur = 1.2
	sun.light_bake_mode = Light3D.BAKE_DISABLED
	_ext_dir_lights.add_child(sun)

	var sky_fill_1 := DirectionalLight3D.new()
	sky_fill_1.name = "MarsSkyFillSE"
	# Shines from North-East (+Z, +X) toward South-West so shaded north front walls & airlocks
	# receive soft warm Martian sky-dome fill (2-split CSM keeps crisp ~0.75 cm near shadow texels
	# so zero sunlight/sky-fill bleeds through 26 cm roof slabs, while halving CSM cost vs 4-split).
	sky_fill_1.rotation_degrees = Vector3(-34, 38, 0)
	sky_fill_1.light_color = Color(0.98, 0.78, 0.62)
	sky_fill_1.light_energy = 0.90
	sky_fill_1.light_specular = 0.12
	sky_fill_1.light_indirect_energy = 0.0
	sky_fill_1.shadow_enabled = true
	sky_fill_1.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sky_fill_1.directional_shadow_split_1 = 0.14
	sky_fill_1.directional_shadow_blend_splits = true
	sky_fill_1.directional_shadow_max_distance = 110.0
	sky_fill_1.directional_shadow_fade_start = 0.80
	sky_fill_1.directional_shadow_pancake_size = 24.0
	sky_fill_1.shadow_bias = 0.015
	sky_fill_1.shadow_normal_bias = 0.06
	sky_fill_1.shadow_blur = 1.4
	sky_fill_1.light_bake_mode = Light3D.BAKE_DISABLED
	_ext_dir_lights.add_child(sky_fill_1)
	_sky_fill_1 = sky_fill_1

	var sky_fill_2 := DirectionalLight3D.new()
	sky_fill_2.name = "MarsSkyFillWSW"
	# Shines from North-West (+Z, -X) toward South-East to balance sky-dome bounce across both north & west faces.
	sky_fill_2.rotation_degrees = Vector3(-34, -44, 0)
	sky_fill_2.light_color = Color(0.96, 0.76, 0.60)
	sky_fill_2.light_energy = 0.72
	sky_fill_2.light_specular = 0.10
	sky_fill_2.light_indirect_energy = 0.0
	sky_fill_2.shadow_enabled = true
	sky_fill_2.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sky_fill_2.directional_shadow_split_1 = 0.14
	sky_fill_2.directional_shadow_blend_splits = true
	sky_fill_2.directional_shadow_max_distance = 110.0
	sky_fill_2.directional_shadow_fade_start = 0.80
	sky_fill_2.directional_shadow_pancake_size = 24.0
	sky_fill_2.shadow_bias = 0.015
	sky_fill_2.shadow_normal_bias = 0.06
	sky_fill_2.shadow_blur = 1.4
	sky_fill_2.light_bake_mode = Light3D.BAKE_DISABLED
	_ext_dir_lights.add_child(sky_fill_2)
	_sky_fill_2 = sky_fill_2

	var env := WorldEnvironment.new()
	env.name = "WorldEnvironment"
	var e := Environment.new()
	var sky := Sky.new()
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = MarsSkyShader
	sky.sky_material = sky_mat
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	# Zero global unshadowed ambient so sealed hab interiors stay dark when switches are OFF
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.0, 0.0, 0.0)
	e.ambient_light_energy = 0.0
	e.ambient_light_sky_contribution = 0.0
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	# Default SSAO & SSIL OFF for locked 144 Hz native 2560x1440 (avoids +5.3 ms Forward+ normal_roughness prepass);
	# per-room ReflectionProbe ambient bounce volumes + SHADOW_CUBE OmniLights + baked GLB AO provide crisp indoor
	# shading, and players can toggle SSAO/SSIL live anytime in the Options (O) menu!
	e.ssao_enabled = false
	e.ssao_radius = 0.65
	e.ssao_intensity = 1.10
	e.ssao_power = 1.6
	e.ssil_enabled = false
	e.ssil_radius = 4.5
	e.ssil_intensity = 1.45
	e.ssil_sharpness = 0.98
	e.ssil_normal_rejection = 1.0
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	e.tonemap_exposure = 1.12
	e.glow_enabled = true
	e.glow_intensity = 0.25
	e.glow_bloom = 0.08
	e.glow_hdr_threshold = 1.15
	env.environment = e
	add_child(env)
	_world_env = env

	mars_clock = MarsClockScript.new()
	mars_clock.name = "MarsClock"
	add_child(mars_clock)
	mars_clock.call("setup", sun, sky_fill_1, sky_fill_2, sky_mat, e, 1, MarsClockScript.DEFAULT_START_MINUTES)
	_last_day_t = _get_mars_daylight_factor()
	_sync_ground_haze()
	mars_clock.time_changed.connect(_on_mars_time_changed)

func _build_hab_shell(hab_root: Node3D, hab_name: String, living_size: Vector3) -> void:
	var root := Node3D.new()
	root.name = "ShellProps"
	hab_root.add_child(root)
	# Continuous printed shell: rounded corners, no segment gaps. Spans basement→living→vault.
	var wall_y0 := BASEMENT_Y - 0.10
	var wall_h := (LIVING_Y + LIVING_WALL_H + ROOF_WALL_EXTRA_H) - wall_y0
	_print_csg = CSGCombiner3D.new()
	_print_csg.name = "PrintShellCSG"
	_print_csg.use_collision = true
	_print_csg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	hab_root.add_child(_print_csg)
	_printed_shell(root, H2_X0, H2_X1, H2_Z0, H2_Z1, wall_y0, wall_h, PRINT, 3.6, true)
	_box(Vector3(living_size.x + 2.5, 0.22, living_size.z + 2.5), CONCRETE_DARK, Vector3(0, -2.8, 0), root)

func _printed_shell(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	y0: float,
	h: float,
	color: Color,
	airlock_gap: float,
	use_csg: bool
) -> void:
	## Continuous print loop. Walls end at exact corner centerlines (wx/wz) so
	## r = WALL_T/2 bullnoses cap outer corners flush (zero step-out, zero V-gap).
	var t := WALL_T
	var r := minf(CORNER_R, minf(x1 - x0, z1 - z0) * 0.2)
	var wx0 := x0 - t * 0.5
	var wx1 := x1 + t * 0.5
	var wz0 := z0 - t * 0.5
	var wz1 := z1 + t * 0.5
	var yc := y0 + h * 0.5
	var span_x := wx1 - wx0
	var span_z := wz1 - wz0
	var gap_half := airlock_gap * 0.5
	if use_csg and _print_csg != null:
		# West, East, South: exact centerline-to-centerline spans
		_csg_box(Vector3(t, h, span_z), Vector3(wx0, yc, (wz0 + wz1) * 0.5))
		_csg_box(Vector3(t, h, span_z), Vector3(wx1, yc, (wz0 + wz1) * 0.5))
		_csg_box(Vector3(span_x, h, t), Vector3((wx0 + wx1) * 0.5, yc, wz0))
		# North wall: printed continuously floor-to-vault just like interior walls, with a clean
		# rough opening cut on the ground floor for the beefy bolted-in prefab airlock cassette.
		_csg_box(Vector3(span_x, h, t), Vector3((wx0 + wx1) * 0.5, yc, wz1))
		if airlock_gap > 0.0:
			var air_ftop := LIVING_Y + FLOOR_T * 0.5
			var air_h := 2.26
			var cut_air := CSGBox3D.new()
			cut_air.operation = CSGShape3D.OPERATION_SUBTRACTION
			cut_air.size = Vector3(1.64, air_h, t + 0.16)
			cut_air.position = Vector3(0.0, air_ftop + air_h * 0.5, wz1)
			cut_air.material = _ensure_print_mat()
			_print_csg.add_child(cut_air)
		# Exterior L_OUT corners: bullnose at exact centerline intersections
		_csg_bullnose(wx0, wz0, y0, h, r)
		_csg_bullnose(wx1, wz0, y0, h, r)
		_csg_bullnose(wx1, wz1, y0, h, r)
		_csg_bullnose(wx0, wz1, y0, h, r)
		# Inner shell L_IN corners: ADD cove (□ − ¼cyl)
		_csg_cove(x0, z0, y0, h, 1.0, 1.0, r)
		_csg_cove(x1, z0, y0, h, -1.0, 1.0, r)
		_csg_cove(x0, z1, y0, h, 1.0, -1.0, r)
		_csg_cove(x1, z1, y0, h, -1.0, -1.0, r)
	else:
		_box(Vector3(t, h, span_z + t), color, Vector3(wx0, yc, (wz0 + wz1) * 0.5), parent)
		_box(Vector3(t, h, span_z + t), color, Vector3(wx1, yc, (wz0 + wz1) * 0.5), parent)
		_box(Vector3(span_x + t, h, t), color, Vector3((wx0 + wx1) * 0.5, yc, wz0), parent)
		if -gap_half > wx0:
			_box(
				Vector3((-gap_half) - wx0, h, t),
				color,
				Vector3((wx0 + (-gap_half)) * 0.5, yc, wz1),
				parent
			)
		if wx1 > gap_half:
			_box(
				Vector3(wx1 - gap_half, h, t),
				color,
				Vector3((gap_half + wx1) * 0.5, yc, wz1),
				parent
			)
	# Background habs keep simple visual beads; H2 uses real normal-mapped lavacrete shader
	if not use_csg:
		var bead_h := 0.09
		var n_beads := int(h / bead_h)
		for bi in range(n_beads):
			var ly := y0 + bead_h * (float(bi) + 0.5)
			var stripe := color.lightened(0.05 if (bi % 2) == 0 else 0.0)
			var bz := (z1 - z0) - 2.0 * r
			_box(Vector3(0.05, bead_h * 0.7, bz), stripe, Vector3(wx0 - t * 0.5 - 0.02, ly, (z0 + z1) * 0.5), parent, 1.0, false)
			_box(Vector3(0.05, bead_h * 0.7, bz), stripe, Vector3(wx1 + t * 0.5 + 0.02, ly, (z0 + z1) * 0.5), parent, 1.0, false)

func _shell_corner_csg(cx: float, cz: float, yc: float, h: float, r: float, t: float, a0: float, a1: float) -> void:
	var segs := 8
	for i in range(segs):
		var u0 := lerpf(a0, a1, float(i) / float(segs))
		var u1 := lerpf(a0, a1, float(i + 1) / float(segs))
		var um := (u0 + u1) * 0.5
		_csg_box(
			Vector3(t, h, absf(u1 - u0) * r * 1.15),
			Vector3(cx + cos(um) * r, yc, cz + sin(um) * r),
			-um + PI * 0.5
		)

func _shell_corner_mesh(
	parent: Node3D, cx: float, cz: float, yc: float, h: float, r: float, t: float, a0: float, a1: float, color: Color
) -> void:
	var segs := 8
	for i in range(segs):
		var u0 := lerpf(a0, a1, float(i) / float(segs))
		var u1 := lerpf(a0, a1, float(i + 1) / float(segs))
		var um := (u0 + u1) * 0.5
		var leaf := _box(
			Vector3(t, h, absf(u1 - u0) * r * 1.15),
			color,
			Vector3(cx + cos(um) * r, yc, cz + sin(um) * r),
			parent
		)
		leaf.rotation.y = -um + PI * 0.5

func _airlock_node(parent: Node3D, half_depth: float) -> void:
	## Exterior pressurized EVA airlock vestibule module docked to the prefab north bulkhead
	var z := half_depth + 0.15
	_prop_box(Vector3(2.85, 2.66, 1.35), CONCRETE_DARK, Vector3(0, 1.33, z + 0.42), parent, 0.78, true, true)
	var r := 1.48
	for i in range(6):
		var ang := float(i) * TAU / 6.0
		var px := cos(ang) * r * 0.84
		var pz := z + 1.55 + sin(ang) * r * 0.35
		_prop_box(Vector3(1.10, 2.40, 0.22), STEEL, Vector3(px, 1.24, pz), parent, 0.48, true, true, -ang)
	_prop_box(Vector3(2.1, 0.18, 2.1), STEEL, Vector3(0, 2.52, z + 1.55), parent, 0.48, false, true)
	_door_marker(parent, Vector3(0, 1.15, z + 0.08), 1.36, 2.10, "HATCH")

func _door_marker(
	parent: Node3D,
	pos: Vector3,
	width: float,
	height: float,
	kind: String,
	face_axis: String = "z"
) -> void:
	## Static exterior hatch marker (used for exterior airlock node)
	var col := DOOR if kind == "SLIDE" else STEEL
	var leaf_size := Vector3(width, height, 0.08) if face_axis == "z" else Vector3(0.08, height, width)
	_box(leaf_size, col, pos, parent)

func _add_prefab_door(
	parent: Node3D,
	center_xz: Vector2,
	floor_top: float,
	open_w: float,
	open_h: float,
	kind: String,
	face_axis: String = "z",
	slide_sign: float = 1.0
) -> Node3D:
	## Architectural Martian-hab prefab sliding door cassette:
	## brushed-aluminum casings & threshold, recessed bevel composite leaf (warm ceramic-titanium
	## for interior SLIDE doors; heavy slate-titanium for pressure HATCHes), stainless kickplates,
	## sculpted cylindrical pull handles on machined escutcheons, barrel guide rollers, and muted accent plaque.
	var door_root := Node3D.new()
	door_root.name = "PrefabDoor_%s" % kind
	door_root.position = Vector3(center_xz.x, floor_top, center_xz.y)
	door_root.rotation.y = 0.0 if face_axis == "z" else -PI * 0.5
	parent.add_child(door_root)

	var jamb_t := 0.035
	var clear_w := open_w - 2.0 * jamb_t
	var head_t := 0.055
	var clear_h := open_h - head_t
	var trim_over := 0.055 # sleek overlap onto flat printed wall face
	var jamb_u_w := jamb_t + trim_over # 0.09 m total side moulding width
	var jamb_u_off := clear_w * 0.5 + jamb_u_w * 0.5
	var total_w := clear_w + 2.0 * jamb_u_w
	var trim_proud := 0.018
	var head_outer_h := head_t + 0.03

	var is_hatch := (kind == "HATCH")
	var frame_m := _pbr_mat("brushed_steel", Color(0.54, 0.56, 0.59) if not is_hatch else Color(0.36, 0.39, 0.43))
	var jamb_in_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	var track_m := _pbr_mat("powdercoat", Color(0.14, 0.16, 0.18))
	var steel_m := _pbr_mat("brushed_steel", Color(0.64, 0.66, 0.69))
	var leaf_col := Color(0.34, 0.36, 0.40) if is_hatch else DOOR
	var inset_col := Color(0.27, 0.29, 0.33) if is_hatch else Color(0.68, 0.65, 0.60)
	var accent_col := Color(0.68, 0.52, 0.26) if is_hatch else Color(0.56, 0.37, 0.26) # muted terracotta / ochre zone strip
	var leaf_m := _pbr_mat("powdercoat", leaf_col)
	var inset_m := _pbr_mat("powdercoat", inset_col)
	var accent_m := _pbr_mat("powdercoat", accent_col)
	var plaque_m := _pbr_mat("powdercoat", Color(0.19, 0.21, 0.24))

	# Brushed aluminum outer casing/moulding on both wall faces (left & right jambs)
	for side: float in [-1.0, 1.0]:
		for face: float in [-1.0, 1.0]:
			_prop_pbr_box(
				Vector3(jamb_u_w, open_h + 0.03, trim_proud),
				frame_m,
				Vector3(side * jamb_u_off, (open_h + 0.03) * 0.5, face * (WALL_T * 0.5 + trim_proud * 0.5)),
				door_root,
				false,
				true
			)

	# Unified brushed aluminum top header moulding + track beam capping both side casings
	var head_mi := _prop_pbr_box(
		Vector3(total_w, head_outer_h, WALL_T + trim_proud * 2.0),
		frame_m,
		Vector3(0.0, clear_h + head_outer_h * 0.5, 0.0),
		door_root,
		true,
		true
	)
	head_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	# Dark recessed top track rail under header soffit
	_prop_pbr_box(
		Vector3(clear_w + 0.04, 0.018, 0.072),
		track_m,
		Vector3(0.0, clear_h + 0.004, 0.0),
		door_root,
		false,
		false
	)

	# Strike-side inner jamb liner (solid) + acoustic/pressure gasket receiver
	var strike_dir := -slide_sign
	var strike_mi := _prop_pbr_box(
		Vector3(jamb_t, clear_h, WALL_T + 0.006),
		jamb_in_m,
		Vector3(strike_dir * (clear_w * 0.5 + jamb_t * 0.5), clear_h * 0.5, 0.0),
		door_root,
		true,
		true
	)
	strike_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	_prop_pbr_box(
		Vector3(0.012, clear_h, 0.068),
		track_m,
		Vector3(strike_dir * (clear_w * 0.5 + 0.003), clear_h * 0.5, 0.0),
		door_root,
		false,
		false
	)

	# Pocket-side split inner jamb cheeks flanking the 0.072 m door pocket slot
	var slot_half := 0.036
	var cheek_d := (WALL_T + 0.006) * 0.5 - slot_half
	for face: float in [-1.0, 1.0]:
		var cz := face * (slot_half + cheek_d * 0.5)
		var cheek_mi := _prop_pbr_box(
			Vector3(jamb_t, clear_h, cheek_d),
			jamb_in_m,
			Vector3(slide_sign * (clear_w * 0.5 + jamb_t * 0.5), clear_h * 0.5, cz),
			door_root,
			true,
			true
		)
		cheek_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED

	# Brushed aluminum floor threshold sill plate
	_prop_pbr_box(
		Vector3(clear_w + 0.02, 0.012, WALL_T + 0.024),
		steel_m,
		Vector3(0.0, 0.006, 0.0),
		door_root,
		false,
		false
	)

	# Sliding door leaf: wider than clear_w by 0.045 m so it seals flush into both jamb channels when closed
	var leaf_w := clear_w + 0.045
	var leaf_h := clear_h + 0.02
	var leaf_t := 0.044 # recessed core thickness; outer perimeter stiles sit proud to 0.054 m
	var stile_w := 0.082
	var rail_h := 0.088
	var stile_proud := 0.005
	var door: Node3D = SlideDoorScript.new()
	door.name = "SlideDoor"
	door.position = Vector3(0.0, clear_h * 0.5 + 0.005, 0.0)
	door_root.add_child(door)

	# Recessed main core panel (collision + shadow body)
	var leaf := _prop_pbr_box(Vector3(leaf_w, leaf_h, leaf_t), inset_m, Vector3.ZERO, door, true, true)
	leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	leaf.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC

	# Architectural proud perimeter stiles, top/bottom rails & mid transom creating crisp recessed upper/lower panels
	for face: float in [-1.0, 1.0]:
		var fz := face * (leaf_t * 0.5 + stile_proud * 0.5)
		# Left & right vertical stiles
		for sx: float in [-1.0, 1.0]:
			_prop_pbr_box(Vector3(stile_w, leaf_h, stile_proud), leaf_m, Vector3(sx * (leaf_w * 0.5 - stile_w * 0.5), 0.0, fz), leaf, false, false)
		# Top, bottom, and mid architectural rails
		_prop_pbr_box(Vector3(leaf_w - stile_w * 2.0, rail_h, stile_proud), leaf_m, Vector3(0.0, leaf_h * 0.5 - rail_h * 0.5, fz), leaf, false, false)
		_prop_pbr_box(Vector3(leaf_w - stile_w * 2.0, rail_h * 1.15, stile_proud), leaf_m, Vector3(0.0, -leaf_h * 0.5 + rail_h * 0.575, fz), leaf, false, false)
		_prop_pbr_box(Vector3(leaf_w - stile_w * 2.0, 0.072, stile_proud), leaf_m, Vector3(0.0, -0.04, fz), leaf, false, false)

		# Brushed aluminum bottom kickplate (20 cm tall)
		var kick_h := 0.20
		_prop_pbr_box(Vector3(leaf_w - 0.04, kick_h, 0.004), steel_m, Vector3(0.0, -leaf_h * 0.5 + kick_h * 0.5 + 0.008, face * (leaf_t * 0.5 + stile_proud + 0.002)), leaf, false, false)

		# Subtle muted zone-coded horizontal accent band & dark titanium plaque above handle
		_prop_pbr_box(Vector3(leaf_w - stile_w * 2.1, 0.026, 0.004), accent_m, Vector3(0.0, 0.16, fz + face * 0.001), leaf, false, false)
		_prop_pbr_box(Vector3(0.15, 0.048, 0.005), plaque_m, Vector3(strike_dir * (clear_w * 0.5 - 0.15), 0.29, fz + face * 0.002), leaf, false, false)

		# Machined brushed-steel escutcheon backplate + sculpted cylindrical pull handle
		var hx := strike_dir * (clear_w * 0.5 - 0.082)
		_prop_pbr_box(Vector3(0.044, 0.38, 0.006), steel_m, Vector3(hx, -0.04, face * (leaf_t * 0.5 + stile_proud + 0.003)), leaf, false, false)
		_add_bar_handle(
			leaf,
			Vector3(hx, -0.04, face * (leaf_t * 0.5 + stile_proud + 0.005)),
			0.32,
			"y",
			Vector3(0.0, 0.0, face),
			steel_m,
			0.0095
		)

		# Sculpted cylindrical hinge/guide barrels near pocket edge
		for hy: float in [-0.62, 0.62]:
			_prop_cyl(0.008, 0.008, 0.095, steel_m, Vector3(slide_sign * (leaf_w * 0.5 - 0.028), hy, fz + face * 0.004), leaf, Vector3.ZERO, false, 10)

	# Leading strike-edge brushed aluminum nose strip
	_prop_pbr_box(Vector3(0.008, leaf_h, leaf_t + stile_proud * 2.0), steel_m, Vector3(strike_dir * (leaf_w * 0.5 + 0.002), 0.0, 0.0), leaf, false, false)

	if is_hatch:
		# Reinforced hatch pressure rib
		_prop_pbr_box(Vector3(leaf_w - 0.10, 0.055, leaf_t + stile_proud * 2.0 + 0.008), accent_m, Vector3(0.0, -0.04, 0.0), leaf, false, false)
	door.call("setup", leaf, Vector3(slide_sign, 0.0, 0.0), clear_w + 0.015)
	return door

func _draw_tunnel_rect(parent: Node3D, wall_x: float, inward_sign: float, base_y: float, width: float, height: float, _title: String) -> void:
	## Flat non-colliding rectangle drawn on the basement end wall to mark future tunnel opening
	var x_face := wall_x + inward_sign * 0.015
	var x_frame := wall_x + inward_sign * 0.025
	var cy := base_y + height * 0.5
	var border := 0.055
	var frame_col := Color(0.88, 0.72, 0.28)
	_box(Vector3(0.01, height, width), Color(0.22, 0.24, 0.28), Vector3(x_face, cy, 0.0), parent, 0.55, false)
	# Top & bottom horizontal bars
	_box(Vector3(0.02, border, width), frame_col, Vector3(x_frame, base_y + height - border * 0.5, 0.0), parent, 1.0, false)
	_box(Vector3(0.02, border, width), frame_col, Vector3(x_frame, base_y + border * 0.5, 0.0), parent, 1.0, false)
	# Left & right vertical bars
	_box(Vector3(0.02, height, border), frame_col, Vector3(x_frame, cy, -width * 0.5 + border * 0.5), parent, 1.0, false)
	_box(Vector3(0.02, height, border), frame_col, Vector3(x_frame, cy, width * 0.5 - border * 0.5), parent, 1.0, false)

func _wall_x(parent: Node3D, x: float, z0: float, z1: float, y0: float, h: float) -> void:
	## Interior partition — unions into print CSG (corners filleted separately)
	if absf(z1 - z0) < 0.05:
		return
	var zc := (z0 + z1) * 0.5
	var size := Vector3(WALL_T, h, absf(z1 - z0))
	var pos := Vector3(x, y0 + h * 0.5, zc)
	if _print_csg != null:
		_csg_box(size, pos)
	else:
		_box(size, PRINT.darkened(0.04), pos, parent)

func _wall_z(parent: Node3D, z: float, x0: float, x1: float, y0: float, h: float) -> void:
	if absf(x1 - x0) < 0.05:
		return
	var xc := (x0 + x1) * 0.5
	var size := Vector3(absf(x1 - x0), h, WALL_T)
	var pos := Vector3(xc, y0 + h * 0.5, z)
	if _print_csg != null:
		_csg_box(size, pos)
	else:
		_box(size, PRINT.darkened(0.04), pos, parent)

func _floor(parent: Node3D, x0: float, x1: float, z0: float, z1: float, y: float, color: Color, style: int = 0) -> void:
	var is_living := absf(y - LIVING_Y) < 0.01
	var slab_t := LIVING_FLOOR_T if is_living else FLOOR_T
	var yc := (LIVING_Y + FLOOR_T * 0.5 - LIVING_FLOOR_T * 0.5) if is_living else y
	var mi := _box(
		Vector3(absf(x1 - x0), slab_t, absf(z1 - z0)),
		color,
		Vector3((x0 + x1) * 0.5, yc, (z0 + z1) * 0.5),
		parent
	)
	mi.material_override = _ensure_floor_mat(color, style)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED

func _stair_dims() -> Dictionary:
	## West–East stair: centered in common near private/common line; descends west (−X) → east (+X)
	var living_top := LIVING_Y + FLOOR_T * 0.5
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	var drop := living_top - basement_top
	var steps := int(ceili(drop / STAIR_RISE))
	var rise := drop / float(steps)
	var run := STAIR_RUN
	var run_len := float(steps) * run
	var start_x := -run_len * 0.5 ## top west (−X); spans ≈ −2.24…+2.24
	var end_x := start_x + run_len
	return {
		"living_top": living_top,
		"basement_top": basement_top,
		"drop": drop,
		"steps": steps,
		"rise": rise,
		"run": run,
		"start_x": start_x,
		"end_x": end_x,
		"z": STAIR_Z,
		"width": STAIR_WIDTH,
	}

func _build_h2_living(hab_root: Node3D, hab_name_override: String = "", empty_block2: bool = false) -> Node3D:
	var root := Node3D.new()
	root.name = "H2_Living"
	root.add_to_group("review_living")
	hab_root.add_child(root)
	var y0 := LIVING_Y
	var h := LIVING_WALL_H
	var wall_h := LIVING_WALL_H + ROOF_WALL_EXTRA_H
	var sd: Dictionary = _stair_dims()
	var well_x0: float = sd.start_x
	var well_x1: float = sd.end_x + 0.15
	var well_z0: float = STAIR_Z - sd.width * 0.5 - 0.1
	var well_z1: float = STAIR_Z + sd.width * 0.5 + 0.1

	var t2 := WALL_T * 0.5
	var wx0 := H2_X0 - t2
	var wx1 := H2_X1 + t2
	var wz0 := H2_Z0 - t2
	const BERTH_DIV_Z := -2.475 # exact midpoint between SHELL_S (-5.10) and B2_N inner face (+0.15) -> 2.475 m clear each
	# Berth doors shifted identically toward north of each equalized berth (0.25 m from north wall)
	const B1_DOOR_Z := -3.375
	const B2_DOOR_Z := -0.60
	# Hygiene door slightly north of center, centered in the middle low-privacy sink vestibule
	const HYG_DOOR_Z := -2.25
	var door_jamb := 0.5 # crisp rough opening for prefabbed door cassette
	var living_top := y0 + FLOOR_T * 0.5
	const LIVING_DOOR_H := 2.10
	var door_top_y := living_top + LIVING_DOOR_H
	var header_h := (y0 + wall_h) - door_top_y

	# Continuous walls extending seamlessly into the vaulted ceiling (trimmed by _trim_csg_to_roof)
	_wall_z(root, BERTH_DIV_Z, wx0, -4.6, y0, wall_h) # B1/B2 divider
	_wall_z(root, 0.3, wx0, -4.6, y0, wall_h) # B2 north
	_wall_x(root, -4.6, wz0, B1_DOOR_Z - door_jamb, y0, wall_h) # CORR_W south
	_wall_x(root, -4.6, B1_DOOR_Z - door_jamb, B1_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, -4.6, B1_DOOR_Z + door_jamb, B2_DOOR_Z - door_jamb, y0, wall_h) # CORR_W mid (spans divider)
	_wall_x(root, -4.6, B2_DOOR_Z - door_jamb, B2_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, -4.6, B2_DOOR_Z + door_jamb, 0.3, y0, wall_h) # CORR_W north

	_wall_z(root, BERTH_DIV_Z, 4.6, wx1, y0, wall_h) # B3/B4 divider
	_wall_z(root, 0.3, 4.6, wx1, y0, wall_h) # B4 north
	_wall_x(root, 4.6, wz0, B1_DOOR_Z - door_jamb, y0, wall_h) # CORR_E south
	_wall_x(root, 4.6, B1_DOOR_Z - door_jamb, B1_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, 4.6, B1_DOOR_Z + door_jamb, B2_DOOR_Z - door_jamb, y0, wall_h) # CORR_E mid (spans divider)
	_wall_x(root, 4.6, B2_DOOR_Z - door_jamb, B2_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, 4.6, B2_DOOR_Z + door_jamb, 0.3, y0, wall_h) # CORR_E north

	_wall_z(root, 0.3, -2.15, 2.15, y0, wall_h) # HYG_N continuous crossbar
	_wall_x(root, 0.0, wz0, 0.3, y0, wall_h) # shared wet wall
	_wall_x(root, -2.15, wz0, HYG_DOOR_Z - door_jamb, y0, wall_h) # HW_W south
	_wall_x(root, -2.15, HYG_DOOR_Z - door_jamb, HYG_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, -2.15, HYG_DOOR_Z + door_jamb, 0.3, y0, wall_h) # HW_W north
	_wall_x(root, 2.15, wz0, HYG_DOOR_Z - door_jamb, y0, wall_h) # HE_E south
	_wall_x(root, 2.15, HYG_DOOR_Z - door_jamb, HYG_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, 2.15, HYG_DOOR_Z + door_jamb, 0.3, y0, wall_h) # HE_E north

	# All 12 living T-junctions: BOTH reentrants coved full-height to ceiling, far face FLAT
	_csg_t_into_x(BERTH_DIV_Z, wx0, y0, wall_h, false) # T:SHELL_W|B1_B2_DIV
	_csg_t_into_x(0.3, wx0, y0, wall_h, false) # T:SHELL_W|B2_N (/B2 + /COMMON)
	_csg_t_into_x(BERTH_DIV_Z, -4.6, y0, wall_h, true) # T:CORR_W|B1_B2_DIV
	_csg_t_into_z(-4.6, wz0, y0, wall_h, false) # T:SHELL_S|CORR_W (/B1 + /HALL_W)
	_csg_t_into_z(-2.15, wz0, y0, wall_h, false) # T:SHELL_S|HW_W (/HALL_W + /HW)
	_csg_t_into_z(0.0, wz0, y0, wall_h, false) # T:SHELL_S|WET (/HW + /HE)
	_csg_t_into_z(0.0, 0.3, y0, wall_h, true) # T:HYG_N|WET (/HW + /HE; /COMMON flat)
	_csg_t_into_z(2.15, wz0, y0, wall_h, false) # T:SHELL_S|HE_E (/HE + /HALL_E)
	_csg_t_into_z(4.6, wz0, y0, wall_h, false) # T:SHELL_S|CORR_E (/HALL_E + /B3)
	_csg_t_into_x(BERTH_DIV_Z, 4.6, y0, wall_h, false) # T:CORR_E|B3_B4_DIV
	_csg_t_into_x(BERTH_DIV_Z, wx1, y0, wall_h, true) # T:SHELL_E|B3_B4_DIV
	_csg_t_into_x(0.3, wx1, y0, wall_h, true) # T:SHELL_E|B4_N (/B4 + /COMMON)

	# Hallway mouth L_OUT corners (walls end at exact centerlines → flush full-height bullnose)
	_csg_outer_l(-4.6, 0.3, y0, wall_h) # HALL_W.NW
	_csg_outer_l(-2.15, 0.3, y0, wall_h) # HALL_W.NE
	_csg_outer_l(2.15, 0.3, y0, wall_h) # HALL_E.NW
	_csg_outer_l(4.6, 0.3, y0, wall_h) # HALL_E.NE

	# Room interiors (floors, doors, inner coves, furnishings)
	var hname: String = hab_name_override if not hab_name_override.is_empty() else String(hab_root.name)
	var hyg_furn_p: Node3D = (_cur_furn_groups.get("hygiene", null) as Node3D) if empty_block2 else null
	_add_berth(root, -11.0, -4.6, -5.1, BERTH_DIV_Z, true, B1_DOOR_Z, "BERTH 1", y0, h, hname, 1, empty_block2)
	_add_berth(root, -11.0, -4.6, BERTH_DIV_Z, 0.3, true, B2_DOOR_Z, "BERTH 2", y0, h, hname, 2, empty_block2)
	_add_berth(root, 4.6, 11.0, -5.1, BERTH_DIV_Z, false, B1_DOOR_Z, "BERTH 3", y0, h, hname, 3, empty_block2)
	_add_berth(root, 4.6, 11.0, BERTH_DIV_Z, 0.3, false, B2_DOOR_Z, "BERTH 4", y0, h, hname, 4, empty_block2)
	_add_hygiene_pod(root, -2.15, 0.0, -5.1, 0.3, false, HYG_DOOR_Z, "HYGIENE W", y0, h, hyg_furn_p, empty_block2)
	_add_hygiene_pod(root, 0.0, 2.15, -5.1, 0.3, true, HYG_DOOR_Z, "HYGIENE E", y0, h, hyg_furn_p, empty_block2)
	# Physical anodized door plaques on corridor walls beside discrete enclosed living rooms
	var up_plaque_y := y0 + FLOOR_T * 0.5 + 1.54
	var wall_off := WALL_T * 0.5 + 0.005
	var berth_acc := Color(0.62, 0.42, 0.30)
	var hyg_acc := Color(0.32, 0.54, 0.62)
	var is_h1 := (hname == "H1")
	var is_h3 := (hname == "H3")
	var b1_lbl := "B1 · UNASSIGNED" if empty_block2 else ("B1 · NADYA" if is_h1 else ("B1 · DR. ELENA" if is_h3 else "B1 · DR. TESSA"))
	var b2_lbl := "B2 · UNASSIGNED" if empty_block2 else ("B2 · CAL" if is_h1 else ("B2 · DR. LUKAS" if is_h3 else "B2 · DR. KEIKO"))
	var b3_lbl := "B3 · UNASSIGNED" if empty_block2 else ("B3 · MATEO" if is_h1 else ("B3 · LIN MEI-HUA" if is_h3 else "B3 · DR. KWAME"))
	var b4_lbl := "B4 · UNASSIGNED" if empty_block2 else ("B4 · DR. SAMIRA" if is_h1 else ("B4 · OLLIE" if is_h3 else "B4 · PLAYER"))
	_add_wall_plaque(root, Vector3(-4.6 + wall_off, up_plaque_y, B1_DOOR_Z + 0.72), PI * 0.5, "CREW Q-01", b1_lbl, berth_acc)
	_add_wall_plaque(root, Vector3(-4.6 + wall_off, up_plaque_y, B2_DOOR_Z - 0.72), PI * 0.5, "CREW Q-02", b2_lbl, berth_acc)
	_add_wall_plaque(root, Vector3(4.6 - wall_off, up_plaque_y, B1_DOOR_Z + 0.72), -PI * 0.5, "CREW Q-03", b3_lbl, berth_acc)
	_add_wall_plaque(root, Vector3(4.6 - wall_off, up_plaque_y, B2_DOOR_Z - 0.72), -PI * 0.5, "CREW Q-04", b4_lbl, berth_acc)
	_add_wall_plaque(root, Vector3(-2.15 - wall_off, up_plaque_y, HYG_DOOR_Z - 0.72), -PI * 0.5, "HAB H-01", "HYGIENE", hyg_acc)
	_add_wall_plaque(root, Vector3(2.15 + wall_off, up_plaque_y, HYG_DOOR_Z - 0.72), PI * 0.5, "HAB H-02", "HYGIENE", hyg_acc)
	_floor(root, -4.6, -2.15, -5.1, 0.3, y0, Color(0.53, 0.49, 0.45), 3)
	_floor(root, 2.15, 4.6, -5.1, 0.3, y0, Color(0.53, 0.49, 0.45), 3)

	# Common inter-floor structural deck (1.20 x 0.60 m basalt-fiber composite sandwich panels)
	var deck_col := Color(0.57, 0.53, 0.48)
	_floor(root, -11.0, 11.0, 0.3, well_z0, y0, deck_col, 3)
	_floor(root, -11.0, 11.0, well_z1, 4.8, y0, deck_col, 3)
	_floor(root, -11.0, -2.25, 4.8, H2_Z1, y0, deck_col, 3)
	_floor(root, 2.25, 11.0, 4.8, H2_Z1, y0, deck_col, 3)
	_floor(root, -11.0, well_x0, well_z0, well_z1, y0, deck_col, 3)
	_floor(root, well_x1, 11.0, well_z0, well_z1, y0, deck_col, 3)

	# Continuous double-sided internal subfloor light-seal embedded inside the 0.34 m slab
	# thickness (multi-voxel opaque core for VoxelGI + shadows; only stairwell open)
	var living_slab_yc := LIVING_Y + FLOOR_T * 0.5 - LIVING_FLOOR_T * 0.5
	var seal_x0 := H2_X0 - WALL_T * 0.6
	var seal_x1 := H2_X1 + WALL_T * 0.6
	var seal_z0 := H2_Z0 - WALL_T * 0.6
	var seal_z1 := H2_Z1 + WALL_T * 0.6
	var seal_mat := StandardMaterial3D.new()
	seal_mat.albedo_color = Color(0.12, 0.12, 0.12)
	seal_mat.roughness = 1.0
	seal_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for rect: Array in [
		[seal_x0, seal_x1, seal_z0, well_z0 + 0.02],
		[seal_x0, seal_x1, well_z1 - 0.02, seal_z1],
		[seal_x0, well_x0 + 0.02, well_z0 - 0.04, well_z1 + 0.04],
		[well_x1 - 0.02, seal_x1, well_z0 - 0.04, well_z1 + 0.04],
	]:
		var s_mi := MeshInstance3D.new()
		var s_bm := BoxMesh.new()
		s_bm.size = Vector3(float(rect[1]) - float(rect[0]), 0.24, float(rect[3]) - float(rect[2]))
		s_mi.mesh = s_bm
		s_mi.material_override = seal_mat
		s_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		s_mi.position = Vector3((float(rect[0]) + float(rect[1])) * 0.5, living_slab_yc, (float(rect[2]) + float(rect[3])) * 0.5)
		root.add_child(s_mi)

	# Engineered inter-floor structural support (cheap ISRU + scavenged descent-stage steel):
	# painted rolled-steel stairwell edge collar + scavenged lander-steel ceiling girders
	var beam_col := Color(0.36, 0.37, 0.38)
	var rim_t := 0.05
	_box(Vector3(well_x1 - well_x0 + rim_t * 2.0, LIVING_FLOOR_T + 0.01, rim_t), beam_col, Vector3((well_x0 + well_x1) * 0.5, living_slab_yc, well_z0 + rim_t * 0.5), root, 1.0, false)
	_box(Vector3(well_x1 - well_x0 + rim_t * 2.0, LIVING_FLOOR_T + 0.01, rim_t), beam_col, Vector3((well_x0 + well_x1) * 0.5, living_slab_yc, well_z1 - rim_t * 0.5), root, 1.0, false)
	_box(Vector3(rim_t, LIVING_FLOOR_T + 0.01, well_z1 - well_z0), beam_col, Vector3(well_x0 + rim_t * 0.5, living_slab_yc, (well_z0 + well_z1) * 0.5), root, 1.0, false)
	_box(Vector3(rim_t, LIVING_FLOOR_T + 0.01, well_z1 - well_z0), beam_col, Vector3(well_x1 - rim_t * 0.5, living_slab_yc, (well_z0 + well_z1) * 0.5), root, 1.0, false)
	# Scavenged steel girders spanning across basement ceiling (under BASEMENT_CEIL_Y = -0.15)
	var girder_y := BASEMENT_CEIL_Y - 0.045
	for gx: float in [-5.575, 0.0, 5.575]:
		if absf(gx) < 0.1:
			_box(Vector3(0.14, 0.09, well_z0 - H2_Z0), beam_col, Vector3(gx, girder_y, (H2_Z0 + well_z0) * 0.5), root, 1.0, false)
			_box(Vector3(0.14, 0.09, H2_Z1 - well_z1), beam_col, Vector3(gx, girder_y, (well_z1 + H2_Z1) * 0.5), root, 1.0, false)
		else:
			_box(Vector3(0.14, 0.09, H2_Z1 - H2_Z0), beam_col, Vector3(gx, girder_y, (H2_Z0 + H2_Z1) * 0.5), root, 1.0, false)
	# Continuous E-W steel header beam along z=2.35 carrying open Storage bay onto 2 printed columns
	_box(Vector3(H2_X1 - (-2.4), 0.11, 0.15), beam_col, Vector3((H2_X1 - 2.4) * 0.5, girder_y - 0.01, 2.35), root, 1.0, false)
	_box(Vector3(11.15, 0.09, 0.12), beam_col, Vector3(0.0, girder_y, well_z1 + 0.06), root, 1.0, false)

	var ftop := y0 + FLOOR_T * 0.5
	var lounge_p: Node3D = (_cur_furn_groups.get("lounge", root) as Node3D) if empty_block2 else root
	var galley_p: Node3D = (_cur_furn_groups.get("galley_dining", root) as Node3D) if empty_block2 else root
	_build_lounge_props(lounge_p, ftop, hname, empty_block2)
	_build_kitchen_props(galley_p, ftop, hname, empty_block2)
	_build_dining_props(galley_p, ftop)
	if not empty_block2:
		if is_h1:
			_build_h1_living_fitout(root, ftop)
		elif is_h3:
			_build_h3_living_fitout(root, ftop)
		else:
			_build_h2_living_fitout(root, ftop)

	# Airlock entryway dark floor pad (trimmed to match beefy prefab cassette)
	_floor(root, -2.25, 2.25, 4.8, H2_Z1, y0, Color(0.32, 0.33, 0.35), 3)
	_build_airlock_interior(root, ftop)
	return root

func _build_lounge_props(root: Node3D, ftop: float, hab_name: String = "", empty_block2: bool = false) -> void:
	## Standardized D-034 Crew Lounge across ALL 6 habs (H1–H6):
	## TV flush on SHELL_W (x = -10.945, facing East +X) above low walnut media console;
	## East 3-seat main sofa at x = -7.52 facing West (-X) with North return chaise along SHELL_N (z = +4.99),
	## and N-S coffee table at (-8.78, +3.45), freeing the entire SW living alcove (z in [0.45..2.05])!
	var frame_m := _pbr_mat("powdercoat", Color(0.24, 0.25, 0.28))
	var frame_lt_m := _pbr_mat("powdercoat", Color(0.30, 0.31, 0.34))
	var wood_m := _pbr_mat("wood", Color(0.56, 0.43, 0.31))
	var rug_edge_m := _pbr_mat("woven_rug", Color(0.28, 0.25, 0.23))
	var rug_body_m := _pbr_mat("woven_rug", Color(0.38, 0.34, 0.31))
	var screen_bezel_m := _pbr_mat("powdercoat", Color(0.15, 0.16, 0.18))

	_prop_pbr_box(Vector3(2.35, 0.014, 3.60), rug_edge_m, Vector3(-8.78, ftop + 0.007, 3.65), root, false, false)
	_prop_pbr_box(Vector3(2.05, 0.017, 3.30), rug_body_m, Vector3(-8.78, ftop + 0.009, 3.65), root, false, false)

	# Hero L-Sectional Sofa GLB (shared across all 6 habs H1–H6 via GlbAssetCache!)
	# Mounted at (-7.52, ftop, 3.56), rotation = ZERO; ThrowPillows_Optional toggled off in bare Block 2 habs.
	var es_x := -7.52
	var es_z := 3.56
	var nr_x := -8.84
	var nr_z := 4.99
	var sofa_glb := _try_mount_living_glb(root, "HabLoungeSofa_GLB", LIVING_GLB_LOUNGE_SOFA, Vector3(es_x, ftop, es_z), 0.0)
	if sofa_glb != null:
		var tp := sofa_glb.find_child("ThrowPillows_Optional", true, false) as Node3D
		if tp != null:
			tp.visible = not empty_block2
	else:
		var sofa_m := _pbr_mat("linen", Color(0.40, 0.37, 0.34))
		_prop_pbr_box(Vector3(0.84, 0.42, 2.85), sofa_m, Vector3(es_x, ftop + 0.21, es_z), root, false, true)
		_prop_pbr_box(Vector3(2.10, 0.42, 0.86), sofa_m, Vector3(nr_x, ftop + 0.21, nr_z), root, false, true)
	# Lightweight invisible Layer-1 colliders matching exact East 3-seat & North return chaise bounds
	var sofa_col_body := StaticBody3D.new()
	sofa_col_body.name = "HabLoungeSofa_Colliders"
	sofa_col_body.collision_layer = 1
	sofa_col_body.collision_mask = 0
	root.add_child(sofa_col_body)
	for cdef: Array in [
		[Vector3(0.84, 0.32, 2.85), Vector3(es_x, ftop + 0.24, es_z)],
		[Vector3(0.09, 0.56, 2.85), Vector3(es_x + 0.40, ftop + 0.54, es_z)],
		[Vector3(2.10, 0.32, 0.86), Vector3(nr_x, ftop + 0.24, nr_z)],
		[Vector3(2.10, 0.56, 0.09), Vector3(nr_x, ftop + 0.54, nr_z + 0.40)],
	]:
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = cdef[0]
		cs.shape = bs
		cs.position = cdef[1]
		sofa_col_body.add_child(cs)

	# Rotated walnut & steel coffee table (0.78 x 1.50 m, aligned N-S facing West TV)
	var ct_x := -8.78
	var ct_z := 3.45
	_prop_pbr_box(Vector3(0.78, 0.044, 1.50), wood_m, Vector3(ct_x, ftop + 0.40, ct_z), root, true, true)
	_prop_pbr_box(Vector3(0.62, 0.026, 1.34), frame_lt_m, Vector3(ct_x, ftop + 0.18, ct_z), root, false, false)
	for lx: float in [ct_x - 0.33, ct_x + 0.33]:
		for lz: float in [ct_z - 0.68, ct_z + 0.68]:
			_prop_cyl(0.017, 0.021, 0.38, frame_m, Vector3(lx, ftop + 0.19, lz), root, Vector3.ZERO, false, 10)
	if not empty_block2:
		_prop_pbr_box(Vector3(0.17, 0.014, 0.24), screen_bezel_m, Vector3(ct_x + 0.08, ftop + 0.43, ct_z - 0.32), root, false, false, Vector3(0.0, 0.22, 0.0))
		_emissive_box(Vector3(0.13, 0.004, 0.20), Color(0.14, 0.30, 0.40), Color(0.16, 0.42, 0.56), 0.7, Vector3(ct_x + 0.08, ftop + 0.439, ct_z - 0.32), root, 0.22)
		_add_ceramic_mug(root, Vector3(ct_x - 0.10, ftop + 0.422, ct_z + 0.35), Color(0.84, 0.81, 0.75), 1.0, true)

	# Crew media & habitat telemetry TV hung flush on WESTERN WALL (SHELL_W, x = -10.945, facing East +X!)
	var tv_z := 3.45
	var tv_x := -10.945
	var tv_root := Node3D.new()
	tv_root.name = "H1_WestWall_TV" if hab_name == "H1" else "WestWall_TV"
	tv_root.add_to_group("lounge_west_wall_tv")
	root.add_child(tv_root)
	_prop_pbr_box(Vector3(0.045, 0.94, 1.68), screen_bezel_m, Vector3(tv_x, ftop + 1.48, tv_z), tv_root, false, true)
	_emissive_box(Vector3(0.012, 0.84, 1.58), Color(0.12, 0.22, 0.28), Color(0.14, 0.32, 0.42), 0.65, Vector3(tv_x + 0.026, ftop + 1.48, tv_z), tv_root)
	# Low walnut & dark-steel media console along SHELL_W directly beneath the TV (x in [-10.95..-10.57], west_gap = 0.05m)
	_prop_pbr_box(Vector3(0.38, 0.44, 1.90), frame_m, Vector3(-10.76, ftop + 0.22, tv_z), tv_root, true, true)
	_prop_pbr_box(Vector3(0.40, 0.036, 1.94), wood_m, Vector3(-10.76, ftop + 0.455, tv_z), tv_root, false, false)

func _build_task_chair(root: Node3D, base_pos: Vector3, yaw: float) -> void:
	## Sculpted aerospace swivel task chair: cylindrical casters, chrome piston, contoured mesh pads & rounded leather armrests
	var metal_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	var chrome_m := _pbr_mat("brushed_steel", Color(0.76, 0.78, 0.81))
	var mesh_m := _pbr_mat("mesh_chair", Color(0.32, 0.34, 0.38))
	var mesh_hi := _pbr_mat("mesh_chair", Color(0.38, 0.40, 0.44))
	var leather_m := _pbr_mat("leather", Color(0.22, 0.23, 0.25))
	var rubber_m := _pbr_mat("powdercoat", Color(0.14, 0.15, 0.16))
	var x := base_pos.x
	var y := base_pos.y
	var z := base_pos.z
	# 5-star hub + tapered cylindrical spokes + real horizontal cylindrical caster wheels
	_prop_cyl(0.044, 0.048, 0.055, metal_m, Vector3(x, y + 0.075, z), root, Vector3.ZERO, false, 14)
	for i in range(5):
		var a := yaw + float(i) * TAU / 5.0
		var dir_x := sin(a)
		var dir_z := cos(a)
		# Spoke arm (cylinder lying horizontally radiating outward)
		_prop_cyl(0.014, 0.019, 0.26, metal_m, Vector3(x + dir_x * 0.135, y + 0.068, z + dir_z * 0.135), root, Vector3(PI * 0.5, a, 0.0), false, 10)
		# Caster fork + real rolling wheel cylinder
		_prop_cyl(0.011, 0.011, 0.030, chrome_m, Vector3(x + dir_x * 0.255, y + 0.048, z + dir_z * 0.255), root, Vector3.ZERO, false, 8)
		_prop_cyl(0.024, 0.024, 0.026, rubber_m, Vector3(x + dir_x * 0.255, y + 0.024, z + dir_z * 0.255), root, Vector3(0.0, a, PI * 0.5), false, 12)
	# Cylindrical gas-lift column + brushed chrome piston
	_prop_cyl(0.027, 0.030, 0.24, metal_m, Vector3(x, y + 0.20, z), root, Vector3.ZERO, false, 14)
	_prop_cyl(0.016, 0.016, 0.16, chrome_m, Vector3(x, y + 0.36, z), root, Vector3.ZERO, false, 14)
	# Sculpted seat cushion, curved spine support, ergonomic backrest, lumbar, headrest & rounded armrests
	var back_dir := Vector3(sin(yaw), 0.0, cos(yaw))
	var right_dir := Vector3(cos(yaw), 0.0, -sin(yaw))
	var seat_mesh := _mesh_superellipsoid(Vector3(0.47, 0.078, 0.46), 0.42, 0.34, false, 16, 10)
	var back_mesh := _mesh_superellipsoid(Vector3(0.44, 0.47, 0.056), 0.40, 0.34, false, 16, 10)
	var lumb_mesh := _mesh_superellipsoid(Vector3(0.38, 0.13, 0.044), 0.52, 0.42, false, 14, 8)
	var head_mesh := _mesh_superellipsoid(Vector3(0.28, 0.125, 0.054), 0.52, 0.42, false, 14, 8)
	var arm_mesh := _mesh_superellipsoid(Vector3(0.062, 0.032, 0.28), 0.48, 0.38, false, 12, 8)
	_prop_cyl(0.11, 0.08, 0.036, metal_m, Vector3(x, y + 0.425, z), root, Vector3.ZERO, false, 14)
	_prop_mesh(seat_mesh, mesh_m, Vector3(x, y + 0.472, z), root, Vector3(0.0, yaw, 0.0), false, Vector3(0.46, 0.07, 0.45))
	_prop_cyl(0.022, 0.026, 0.40, metal_m, Vector3(x, y + 0.65, z) - back_dir * 0.238, root, Vector3(0.0, yaw, 0.0), false, 10)
	_prop_mesh(back_mesh, mesh_m, Vector3(x, y + 0.77, z) - back_dir * 0.212, root, Vector3(0.0, yaw, 0.0), false)
	_prop_mesh(lumb_mesh, mesh_hi, Vector3(x, y + 0.64, z) - back_dir * 0.184, root, Vector3(0.0, yaw, 0.0), false)
	_prop_cyl(0.011, 0.011, 0.07, chrome_m, Vector3(x, y + 1.00, z) - back_dir * 0.210, root, Vector3.ZERO, false, 8)
	_prop_mesh(head_mesh, mesh_hi, Vector3(x, y + 1.06, z) - back_dir * 0.198, root, Vector3(0.0, yaw, 0.0), false)
	for s: float in [-1.0, 1.0]:
		var arm_p := Vector3(x, y + 0.645, z) + right_dir * (s * 0.245)
		_prop_cyl(0.015, 0.017, 0.18, metal_m, Vector3(arm_p.x, y + 0.555, arm_p.z), root, Vector3.ZERO, false, 10)
		_prop_mesh(arm_mesh, leather_m, arm_p, root, Vector3(0.0, yaw, 0.0), false)

func _build_kitchen_props(root: Node3D, ftop: float, hab_name: String = "", empty_block2: bool = false) -> void:
	## Crew Galley: powdercoat cabinetry, speckled stone counter, stainless sink + tubular gooseneck faucet,
	## flush glass induction cooktop with circular burners, brushed steel appliances & bar handles
	var cab_body_m := _pbr_mat("powdercoat", Color(0.32, 0.34, 0.37))
	var cab_door_m := _pbr_mat("powdercoat", Color(0.40, 0.42, 0.46))
	var kick_m := _pbr_mat("powdercoat", Color(0.18, 0.19, 0.21))
	var counter_m := _pbr_mat("ceramic", Color(0.68, 0.66, 0.62))
	var steel_m := _pbr_mat("brushed_steel", Color(0.66, 0.69, 0.72))
	var steel_dk_m := _pbr_mat("brushed_steel", Color(0.46, 0.49, 0.53))
	var glass_m := _pbr_mat("ceramic", Color(0.10, 0.11, 0.13))
	var burner_em := _emissive_mat(Color(0.35, 0.14, 0.12), Color(0.65, 0.20, 0.14), 0.7)

	# Base cabinetry along east wall (x = 10.32..10.98, z = 1.95..4.35)
	var cx := 10.65
	var cz := 3.15
	var clen := 2.40
	var ch := 0.90
	_prop_pbr_box(Vector3(0.58, 0.10, clen - 0.04), kick_m, Vector3(cx + 0.04, ftop + 0.05, cz), root, false, false)
	_prop_pbr_box(Vector3(0.64, ch - 0.14, clen), cab_body_m, Vector3(cx, ftop + 0.10 + (ch - 0.14) * 0.5, cz), root, true, true)
	_prop_pbr_box(Vector3(0.68, 0.045, clen + 0.04), counter_m, Vector3(cx - 0.02, ftop + ch - 0.022, cz), root, true, true)
	_prop_pbr_box(Vector3(0.024, 0.14, clen + 0.04), steel_dk_m, Vector3(10.97, ftop + ch + 0.07, cz), root, false, false)
	for i in range(4):
		var dz := 2.25 + float(i) * 0.60
		_prop_pbr_box(Vector3(0.022, 0.18, 0.56), cab_door_m, Vector3(10.32, ftop + 0.74, dz), root, false, false)
		_prop_pbr_box(Vector3(0.022, 0.50, 0.56), cab_door_m, Vector3(10.32, ftop + 0.37, dz), root, false, false)
		_add_bar_handle(root, Vector3(10.31, ftop + 0.76, dz), 0.16, "z", Vector3(-1.0, 0.0, 0.0), steel_m, 0.007)
		_add_bar_handle(root, Vector3(10.31, ftop + 0.56, dz), 0.16, "z", Vector3(-1.0, 0.0, 0.0), steel_m, 0.007)

	# Recessed stainless galley sink + tubular curved gooseneck chrome faucet (z = 3.70)
	_prop_pbr_box(Vector3(0.42, 0.014, 0.54), steel_dk_m, Vector3(10.62, ftop + ch + 0.004, 3.70), root, false, false)
	_prop_cyl(0.024, 0.026, 0.018, steel_m, Vector3(10.88, ftop + ch + 0.012, 3.70), root, Vector3.ZERO, false, 12)
	_prop_cyl(0.013, 0.014, 0.26, steel_m, Vector3(10.88, ftop + ch + 0.14, 3.70), root, Vector3.ZERO, false, 12)
	_prop_cyl(0.012, 0.012, 0.16, steel_m, Vector3(10.80, ftop + ch + 0.27, 3.70), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	_prop_cyl(0.012, 0.014, 0.065, steel_m, Vector3(10.72, ftop + ch + 0.24, 3.70), root, Vector3.ZERO, false, 12)
	_prop_cyl(0.007, 0.007, 0.08, steel_m, Vector3(10.88, ftop + ch + 0.075, 3.75), root, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
	var htag := hab_name if not hab_name.is_empty() else _cur_hab_tag
	# Wrapper container keeps toggleable VFX children (faucet stream, fridge interior light)
	# immune from direct-child PVS visibility resets while still PVS-culling outdoors as a group!
	var galley_fx_wrap := Node3D.new()
	galley_fx_wrap.name = "GalleyInteractiveFX"
	root.add_child(galley_fx_wrap)
	var galley_stream := HabFixturesControllerScript.build_faucet_stream_node(
		"GalleyFaucetStream",
		Vector3(10.72, ftop + ch + 0.210, 3.70),
		0.198
	)
	galley_fx_wrap.add_child(galley_stream)
	_mark_subtree_no_batch(galley_stream)
	if _fixtures_ctrl != null and not htag.is_empty():
		_fixtures_ctrl.register_faucet("%s:galley_sink" % htag, galley_stream)

	# Flush dual-zone glossy black ceramic induction cooktop with circular burner coils (z = 2.65)
	_prop_pbr_box(Vector3(0.50, 0.014, 0.62), glass_m, Vector3(10.60, ftop + ch + 0.006, 2.65), root, false, false)
	for bz: float in [2.50, 2.80]:
		_prop_cyl(0.088, 0.088, 0.004, burner_em, Vector3(10.60, ftop + ch + 0.015, bz), root, Vector3.ZERO, false, 20)

	# Upper latched overhead galley lockers + integrated brushed-steel microwave/extractor
	_prop_pbr_box(Vector3(0.38, 0.62, 1.56), cab_body_m, Vector3(10.79, ftop + 1.88, 3.55), root, false, true)
	for i in range(3):
		var uz := 3.03 + float(i) * 0.52
		_prop_pbr_box(Vector3(0.022, 0.56, 0.48), cab_door_m, Vector3(10.59, ftop + 1.88, uz), root, false, false)
		_add_bar_handle(root, Vector3(10.58, ftop + 1.68, uz - 0.16), 0.11, "y", Vector3(-1.0, 0.0, 0.0), steel_m, 0.006)
	_prop_pbr_box(Vector3(0.42, 0.36, 0.68), steel_dk_m, Vector3(10.77, ftop + 1.75, 2.40), root, false, true)
	_prop_pbr_box(Vector3(0.02, 0.22, 0.42), glass_m, Vector3(10.55, ftop + 1.76, 2.46), root, false, false)
	_emissive_box(Vector3(0.01, 0.04, 0.10), Color(0.2, 0.7, 0.5), Color(0.2, 0.8, 0.55), 1.1, Vector3(10.548, ftop + 1.82, 2.16), root)

	# Tall brushed-stainless Mars Cold-Storage / Rehydrator Fridge-Freezer (z = 4.78)
	# Hollow upper cold-storage cabinet + hinged upper door swinging +82 deg outward (-X) away from counter!
	var fx := 10.60
	var fz := 4.78
	var fridge_liner_m := _pbr_mat("ceramic", Color(0.76, 0.80, 0.84))
	var fridge_shelf_m := _pbr_mat("ceramic", Color(0.68, 0.75, 0.80))
	# Lower freezer carcass & fixed lower freezer drawer front
	_prop_pbr_box(Vector3(0.72, 0.74, 0.74), steel_dk_m, Vector3(fx, ftop + 0.37, fz), root, true, true)
	_prop_pbr_box(Vector3(0.03, 0.66, 0.70), steel_m, Vector3(fx - 0.37, ftop + 0.36, fz), root, false, false)
	_add_bar_handle(root, Vector3(fx - 0.385, ftop + 0.62, fz), 0.46, "z", Vector3(-1.0, 0.0, 0.0), steel_m, 0.010)

	# Upper hollow fridge cabinet walls (y in [0.74..2.02], wall thickness 4.5 cm, zero corner overlap)
	_prop_pbr_box(Vector3(0.72, 0.045, 0.74), steel_dk_m, Vector3(fx, ftop + 1.9975, fz), root, false, true)
	_prop_pbr_box(Vector3(0.72, 1.235, 0.045), steel_dk_m, Vector3(fx, ftop + 1.3575, fz - 0.3475), root, false, true)
	_prop_pbr_box(Vector3(0.72, 1.235, 0.045), steel_dk_m, Vector3(fx, ftop + 1.3575, fz + 0.3475), root, false, true)
	_prop_pbr_box(Vector3(0.045, 1.235, 0.650), steel_dk_m, Vector3(fx + 0.3375, ftop + 1.3575, fz), root, false, true)
	# Single clean Layer-1 collision volume matching upper fridge cabinet footprint
	var fridge_col_body := StaticBody3D.new()
	fridge_col_body.name = "FridgeUpperCollision"
	fridge_col_body.collision_layer = 1
	fridge_col_body.collision_mask = 0
	fridge_col_body.position = Vector3(fx, ftop + 1.38, fz)
	root.add_child(fridge_col_body)
	var fridge_cs := CollisionShape3D.new()
	var fridge_box := BoxShape3D.new()
	fridge_box.size = Vector3(0.72, 1.28, 0.74)
	fridge_cs.shape = fridge_box
	fridge_col_body.add_child(fridge_cs)

	# Crisp cool-white sanitary inner liner (inset 4 mm inside cavity, zero Z-fighting)
	_prop_pbr_box(Vector3(0.008, 1.220, 0.640), fridge_liner_m, Vector3(fx + 0.310, ftop + 1.3575, fz), root, false, false)
	_prop_pbr_box(Vector3(0.665, 1.220, 0.008), fridge_liner_m, Vector3(fx - 0.018, ftop + 1.3575, fz - 0.320), root, false, false)
	_prop_pbr_box(Vector3(0.665, 1.220, 0.008), fridge_liner_m, Vector3(fx - 0.018, ftop + 1.3575, fz + 0.320), root, false, false)
	_prop_pbr_box(Vector3(0.665, 0.008, 0.632), fridge_liner_m, Vector3(fx - 0.018, ftop + 0.745, fz), root, false, false)
	_prop_pbr_box(Vector3(0.665, 0.008, 0.632), fridge_liner_m, Vector3(fx - 0.018, ftop + 1.970, fz), root, false, false)

	# 3 Interior tempered shelves with brushed front trim (recessed cleanly behind door bins)
	for sy: float in [ftop + 1.04, ftop + 1.35, ftop + 1.66]:
		_prop_pbr_box(Vector3(0.55, 0.014, 0.620), fridge_shelf_m, Vector3(fx + 0.025, sy, fz), root, false, false)
		_prop_pbr_box(Vector3(0.014, 0.018, 0.620), steel_m, Vector3(fx - 0.252, sy, fz), root, false, false)

	# Stocked Mars produce bins, ration packs & chilled hydration cartons (omitted in empty Block 2 habs)
	if not empty_block2:
		var prod_green_m := _pbr_mat("powdercoat", Color(0.32, 0.56, 0.38))
		var prod_terracotta_m := _pbr_mat("powdercoat", Color(0.66, 0.36, 0.24))
		var ration_tan_m := _pbr_mat("powdercoat", Color(0.74, 0.65, 0.48))
		var ration_blue_m := _pbr_mat("powdercoat", Color(0.26, 0.48, 0.68))
		var carton_cream_m := _pbr_mat("ceramic", Color(0.88, 0.86, 0.80))
		# Bottom crisper bins (y = ftop + 0.75..1.02)
		_prop_pbr_box(Vector3(0.46, 0.21, 0.27), prod_green_m, Vector3(fx + 0.02, ftop + 0.858, fz - 0.155), root, false, false)
		_prop_pbr_box(Vector3(0.46, 0.21, 0.27), prod_terracotta_m, Vector3(fx + 0.02, ftop + 0.858, fz + 0.155), root, false, false)
		_prop_pbr_box(Vector3(0.016, 0.036, 0.14), steel_m, Vector3(fx - 0.215, ftop + 0.91, fz - 0.155), root, false, false)
		_prop_pbr_box(Vector3(0.016, 0.036, 0.14), steel_m, Vector3(fx - 0.215, ftop + 0.91, fz + 0.155), root, false, false)
		# Lower shelf: Mars ration crates & stainless meal container (y = ftop + 1.05..1.33)
		_prop_pbr_box(Vector3(0.24, 0.14, 0.22), ration_tan_m, Vector3(fx + 0.04, ftop + 1.12, fz - 0.17), root, false, false)
		_prop_pbr_box(Vector3(0.24, 0.10, 0.19), steel_m, Vector3(fx + 0.02, ftop + 1.10, fz + 0.12), root, false, false)
		_prop_pbr_box(Vector3(0.20, 0.08, 0.16), ration_blue_m, Vector3(fx + 0.02, ftop + 1.19, fz + 0.12), root, false, false)
		# Mid shelf: chilled cartons, electrolyte cans & fresh bowl (y = ftop + 1.36..1.64)
		_prop_pbr_box(Vector3(0.095, 0.21, 0.095), ration_blue_m, Vector3(fx - 0.04, ftop + 1.465, fz - 0.20), root, false, false)
		_prop_pbr_box(Vector3(0.095, 0.21, 0.095), carton_cream_m, Vector3(fx - 0.04, ftop + 1.465, fz - 0.08), root, false, false)
		for ci in range(3):
			var cz_off := 0.06 + float(ci) * 0.085
			_prop_cyl(0.030, 0.030, 0.12, steel_m if ci != 1 else prod_terracotta_m, Vector3(fx - 0.06, ftop + 1.42, fz + cz_off), root, Vector3.ZERO, false, 12)
		# Top shelf: rehydrator foil meal packs & thermal cold carafe (y = ftop + 1.67..1.93)
		_prop_pbr_box(Vector3(0.22, 0.075, 0.24), steel_m, Vector3(fx + 0.02, ftop + 1.708, fz - 0.14), root, false, false)
		_prop_pbr_box(Vector3(0.20, 0.070, 0.22), ration_tan_m, Vector3(fx + 0.02, ftop + 1.782, fz - 0.14), root, false, false)
		_prop_cyl(0.048, 0.056, 0.21, carton_cream_m, Vector3(fx - 0.02, ftop + 1.775, fz + 0.16), root, Vector3.ZERO, false, 14)

	# Hidden-by-default interior cool-white LED strip + soft non-shadow fill (ON only while door is open!)
	var fridge_light := Node3D.new()
	fridge_light.name = "FridgeInteriorLight"
	fridge_light.visible = false
	galley_fx_wrap.add_child(fridge_light)
	_emissive_box(Vector3(0.040, 0.016, 0.56), Color(0.90, 0.96, 1.0), Color(0.82, 0.94, 1.0), 1.65, Vector3(fx - 0.23, ftop + 1.958, fz), fridge_light)
	_emissive_box(Vector3(0.010, 0.96, 0.044), Color(0.88, 0.95, 1.0), Color(0.78, 0.91, 1.0), 1.35, Vector3(fx + 0.300, ftop + 1.36, fz), fridge_light)
	var f_omni := OmniLight3D.new()
	f_omni.name = "FridgeInteriorOmni"
	f_omni.position = Vector3(fx - 0.10, ftop + 1.48, fz)
	f_omni.light_color = Color(0.88, 0.95, 1.0)
	f_omni.light_energy = 0.0
	f_omni.set_meta("open_energy", 0.34)
	f_omni.omni_range = 1.35
	f_omni.omni_attenuation = 1.6
	f_omni.shadow_enabled = false
	f_omni.distance_fade_enabled = false
	fridge_light.add_child(f_omni)
	_mark_subtree_no_batch(fridge_light)

	# Hinged upper stainless fridge door pivoted on North (+Z) outer corner, swinging +82 deg into -X aisle
	var fridge_pivot := Node3D.new()
	fridge_pivot.name = "FridgeDoor_Pivot"
	fridge_pivot.position = Vector3(fx - 0.385, ftop + 1.36, fz + 0.35)
	root.add_child(fridge_pivot)
	_prop_pbr_box(Vector3(0.03, 1.24, 0.70), steel_m, Vector3(0.015, 0.0, -0.35), fridge_pivot, false, false)
	# Magnetic perimeter gasket & two slim interior door storage trays on inner (+X) face
	_prop_pbr_box(Vector3(0.010, 1.20, 0.022), kick_m, Vector3(0.035, 0.0, -0.022), fridge_pivot, false, false)
	_prop_pbr_box(Vector3(0.010, 1.20, 0.022), kick_m, Vector3(0.035, 0.0, -0.678), fridge_pivot, false, false)
	_prop_pbr_box(Vector3(0.010, 0.022, 0.634), kick_m, Vector3(0.035, 0.59, -0.35), fridge_pivot, false, false)
	_prop_pbr_box(Vector3(0.010, 0.022, 0.634), kick_m, Vector3(0.035, -0.59, -0.35), fridge_pivot, false, false)
	for dy_tray: float in [-0.24, 0.22]:
		_prop_pbr_box(Vector3(0.056, 0.012, 0.56), fridge_liner_m, Vector3(0.058, dy_tray, -0.35), fridge_pivot, false, false)
		_prop_pbr_box(Vector3(0.008, 0.065, 0.56), fridge_shelf_m, Vector3(0.084, dy_tray + 0.034, -0.35), fridge_pivot, false, false)
	# Outer bar handle, flush outer water dispenser recess (never pokes through inner face!) & blue temp readout
	_add_bar_handle(fridge_pivot, Vector3(0.0, -0.18, -0.63), 0.52, "y", Vector3(-1.0, 0.0, 0.0), steel_m, 0.010)
	_prop_pbr_box(Vector3(0.012, 0.28, 0.18), kick_m, Vector3(0.002, -0.10, -0.21), fridge_pivot, false, false)
	_emissive_box(Vector3(0.01, 0.025, 0.12), Color(0.25, 0.72, 0.90), Color(0.22, 0.72, 0.95), 1.1, Vector3(-0.005, 0.01, -0.21), fridge_pivot)
	_mark_subtree_no_batch(fridge_pivot)
	if _fixtures_ctrl != null and not htag.is_empty():
		_fixtures_ctrl.register_fridge(htag, fridge_pivot, fridge_light)

func _build_dining_props(root: Node3D, ftop: float) -> void:
	## 4-to-6 seat crew dining table (walnut slab + powdercoat trestle) & contoured chairs on tubular steel legs
	var tx := 5.55
	var tz := 3.55
	var th := 0.76
	var top_m := _pbr_mat("wood", Color(0.56, 0.44, 0.32))
	var leg_m := _pbr_mat("powdercoat", Color(0.22, 0.24, 0.27))
	var seat_m := _pbr_mat("leather", Color(0.36, 0.33, 0.31))
	var tray_m := _pbr_mat("wood", Color(0.42, 0.32, 0.24))
	var bowl_m := _pbr_mat("ceramic", Color(0.76, 0.73, 0.67))
	var pitcher_m := _pbr_mat("brushed_steel", Color(0.72, 0.74, 0.77))

	# Grained walnut dining tabletop + dark powdercoat trestle legs
	_prop_pbr_box(Vector3(2.20, 0.045, 0.96), top_m, Vector3(tx, ftop + th, tz), root, true, true)
	_prop_pbr_box(Vector3(1.88, 0.055, 0.72), leg_m, Vector3(tx, ftop + th - 0.045, tz), root, false, false)
	for lx: float in [tx - 0.86, tx + 0.86]:
		for lz: float in [tz - 0.34, tz + 0.34]:
			_prop_cyl(0.022, 0.028, th - 0.04, leg_m, Vector3(lx, ftop + (th - 0.04) * 0.5, lz), root, Vector3.ZERO, false, 10)
		_prop_cyl(0.018, 0.018, 0.68, leg_m, Vector3(lx, ftop + 0.18, tz), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_prop_cyl(0.018, 0.018, 1.72, leg_m, Vector3(tx, ftop + 0.18, tz), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	# Rounded walnut serving tray + speckled stoneware bowl & hero brushed-steel thermal carafe
	var tray_mesh := _mesh_superellipsoid(Vector3(0.48, 0.022, 0.26), 0.35, 0.28, false, 14, 6)
	var bowl_mesh := _mesh_superellipsoid(Vector3(0.18, 0.085, 0.18), 0.70, 0.70, true, 14, 8)
	_prop_mesh(tray_mesh, tray_m, Vector3(tx, ftop + th + 0.032, tz), root, Vector3.ZERO, false)
	_prop_mesh(bowl_mesh, bowl_m, Vector3(tx - 0.10, ftop + th + 0.068, tz), root, Vector3.ZERO, false)
	var carafe := _mount_drinkware_glb(root, DRINK_GLB_STEEL_CARAFE, Vector3(tx + 0.12, ftop + th + 0.042, tz), 0.35, true)
	if carafe == null:
		_prop_cyl(0.034, 0.048, 0.19, pitcher_m, Vector3(tx + 0.12, ftop + th + 0.135, tz), root, Vector3.ZERO, false, 14)

	# 4 sculpted dining chairs (contoured padded seats & backrests on cylindrical steel legs)
	var d_seat_mesh := _mesh_superellipsoid(Vector3(0.44, 0.055, 0.43), 0.44, 0.36, false, 14, 8)
	var d_back_mesh := _mesh_superellipsoid(Vector3(0.42, 0.32, 0.048), 0.44, 0.36, false, 14, 8)
	var chairs := [
		[Vector3(tx - 0.55, ftop, tz - 0.62), 0.08],
		[Vector3(tx + 0.55, ftop, tz - 0.62), -0.06],
		[Vector3(tx - 0.55, ftop, tz + 0.62), PI - 0.07],
		[Vector3(tx + 0.55, ftop, tz + 0.62), PI + 0.09],
	]
	for ch_def: Array in chairs:
		var cp: Vector3 = ch_def[0]
		var yaw: float = float(ch_def[1])
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var right := Vector3(cos(yaw), 0.0, -sin(yaw))
		_prop_mesh(d_seat_mesh, seat_m, Vector3(cp.x, cp.y + 0.45, cp.z), root, Vector3(0.0, yaw, 0.0), false, Vector3(0.43, 0.05, 0.42))
		_prop_mesh(d_back_mesh, seat_m, Vector3(cp.x, cp.y + 0.72, cp.z) - fwd * 0.19, root, Vector3(0.0, yaw, 0.0), false)
		for sx: float in [-0.18, 0.18]:
			for sz: float in [-0.17, 0.17]:
				var lp := Vector3(cp.x, cp.y + 0.22, cp.z) + right * sx + fwd * sz
				_prop_cyl(0.013, 0.016, 0.44, leg_m, lp, root, Vector3.ZERO, false, 8)
			var up_p := Vector3(cp.x, cp.y + 0.64, cp.z) + right * sx - fwd * 0.19
			_prop_cyl(0.013, 0.014, 0.40, leg_m, up_p, root, Vector3.ZERO, false, 8)

const AIRLOCK_HERO_GLB_PATH := "res://assets/infra/hab_eva_airlock_01.glb"

func _add_airlock_collider_box(
	body: StaticBody3D,
	col_name: String,
	size: Vector3,
	pos: Vector3,
	rot: Vector3 = Vector3.ZERO
) -> CollisionShape3D:
	var cs := CollisionShape3D.new()
	cs.name = col_name
	var box := BoxShape3D.new()
	box.size = size
	cs.shape = box
	cs.position = pos
	if rot != Vector3.ZERO:
		cs.rotation = rot
	body.add_child(cs)
	return cs

func _make_airlock_beacon_mat(beacon_mi: MeshInstance3D) -> StandardMaterial3D:
	## Per-hab duplicated emissive material for InnerStatusBeacon / OuterStatusBeacon so cycling
	## one hab's airlock NEVER mutates shared GlbAssetCache materials or sibling hab beacons!
	var mat := StandardMaterial3D.new()
	mat.roughness = 0.22
	mat.metallic = 0.05
	if beacon_mi != null and beacon_mi.mesh != null and beacon_mi.mesh.get_surface_count() > 0:
		var src_mat: Material = beacon_mi.get_active_material(0)
		if src_mat is StandardMaterial3D:
			var s := src_mat as StandardMaterial3D
			mat.normal_enabled = s.normal_enabled
			mat.normal_texture = s.normal_texture
			mat.normal_scale = s.normal_scale
	mat.emission_enabled = true
	mat.emission = Color(0.28, 0.95, 0.52)
	mat.emission_energy_multiplier = 1.65
	if beacon_mi != null:
		beacon_mi.material_override = mat
		beacon_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		beacon_mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	return mat

func _attach_airlock_door_collider(leaf: Node3D, col_name: String) -> void:
	if leaf == null:
		return
	var body := AnimatableBody3D.new()
	body.name = col_name
	body.sync_to_physics = false
	body.collision_layer = 1
	body.collision_mask = 0
	var cs := CollisionShape3D.new()
	var cbox := BoxShape3D.new()
	cbox.size = Vector3(1.44, 2.14, 0.09)
	cs.shape = cbox
	body.add_child(cs)
	leaf.add_child(body)

func _add_airlock_button(
	parent: Node3D,
	ctrl: Node,
	action: String,
	pos: Vector3,
	hit_size: Vector3,
	btn_rot: Vector3,
	btn_mat: Material,
	radius: float = 0.032,
	add_visual: bool = false
) -> void:
	var btn := AirlockButtonScript.new()
	btn.name = "AirlockBtn_" + action
	btn.position = pos
	parent.add_child(btn)
	btn.call("setup", ctrl, action)
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = hit_size
	cs.shape = box
	btn.add_child(cs)
	if add_visual:
		_prop_cyl(radius, radius * 1.08, 0.024, btn_mat, Vector3.ZERO, btn, btn_rot, false, 14)

func _build_airlock_interior(root: Node3D, ftop: float) -> void:
	## Hero EVA Airlock Module (res://assets/infra/hab_eva_airlock_01.glb via shared GlbAssetCache)
	## wired across H1..H6 with working dual-hatch interlocks, moving door leaves + colliders,
	## per-hab status beacons, recessed ceiling luminaire, interactive control panels, live kPa readouts,
	## exact porch/8.2971-deg ramp/handrail/vaulted-crown colliders, and hab-side mudroom props.
	var frame_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	var jamb_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.23))
	var door_m := _pbr_mat("brushed_steel", Color(0.50, 0.53, 0.58))
	var bolt_m := _pbr_mat("brushed_steel", Color(0.72, 0.75, 0.78))
	var wood_m := _pbr_mat("wood", Color(0.50, 0.40, 0.31))
	var btn_grn_m := _pbr_mat("powdercoat", Color(0.24, 0.72, 0.38))
	var btn_amb_m := _pbr_mat("powdercoat", Color(0.86, 0.56, 0.16))

	var wall_in_z := H2_Z1 # 5.50
	var wall_out_z := H2_Z1 + WALL_T # 5.80
	var wall_mid_z := H2_Z1 + WALL_T * 0.5 # 5.65
	var ch_z0 := wall_out_z # 5.80
	var ch_z1 := 8.40
	var ch_zc := (ch_z0 + ch_z1) * 0.5 # 7.10
	var ch_hw := 1.65
	var outer_z1 := 8.66
	var outer_mid := (ch_z1 + outer_z1) * 0.5 # 8.53

	# Static geometry & collider subtree + animated/interactive controller subtree
	var st_root := Node3D.new()
	st_root.name = "AirlockStatic"
	root.add_child(st_root)
	var ctrl: Node3D = AirlockControllerScript.new()
	ctrl.name = "AirlockController"
	root.add_child(ctrl)
	var doors_root := Node3D.new()
	doors_root.name = "AirlockDoors"
	ctrl.add_child(doors_root)

	# --- 1. HERO EVA AIRLOCK GLB (Shared Compressed VRAM via GlbAssetCache) ---
	var airlock_glb: Node3D = GlbAssetCacheScript.instantiate_glb(AIRLOCK_HERO_GLB_PATH)
	var inner_hatch: Node3D = null
	var outer_hatch: Node3D = null
	var inner_beacon_mi: MeshInstance3D = null
	var outer_beacon_mi: MeshInstance3D = null
	if airlock_glb != null:
		airlock_glb.name = "AirlockHeroGLB"
		_mark_subtree_no_batch(airlock_glb)
		st_root.add_child(airlock_glb)

		# Configure exact shadow casting rules on every GLB mesh subnode
		var glass_and_beacons := {
			"Airlock_GaugeGlass": true,
			"InnerDoorGlass": true,
			"OuterDoorGlass": true,
			"OuterStatusBeacon": true,
			"InnerStatusBeacon": true,
		}
		var shadow_casters := {
			"Airlock_Shell_Static": true,
			"InnerDoorLeaf": true,
			"OuterDoorLeaf": true,
		}
		var stack: Array[Node] = [airlock_glb]
		while not stack.is_empty():
			var cur: Node = stack.pop_back()
			if cur is MeshInstance3D:
				var mi := cur as MeshInstance3D
				var nm := String(mi.name)
				if glass_and_beacons.has(nm):
					mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				elif shadow_casters.has(nm):
					mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
					mi.extra_cull_margin = 2.0
				if nm == "InnerDoorLeaf" or nm == "OuterDoorLeaf":
					mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
			for ch in cur.get_children():
				stack.append(ch)

		# Rebind moving door leaves (carrying viewport glass) onto AirlockDoors + attach moving colliders
		var in_leaf := airlock_glb.find_child("InnerDoorLeaf", true, false) as Node3D
		var in_glass := airlock_glb.find_child("InnerDoorGlass", true, false) as Node3D
		if in_leaf != null:
			if in_glass != null and in_glass.get_parent() != in_leaf:
				in_glass.reparent(in_leaf, true)
			in_leaf.reparent(doors_root, true)
			_attach_airlock_door_collider(in_leaf, "InnerDoorCollider")
			inner_hatch = in_leaf

		var out_leaf := airlock_glb.find_child("OuterDoorLeaf", true, false) as Node3D
		var out_glass := airlock_glb.find_child("OuterDoorGlass", true, false) as Node3D
		if out_leaf != null:
			if out_glass != null and out_glass.get_parent() != out_leaf:
				out_glass.reparent(out_leaf, true)
			out_leaf.reparent(doors_root, true)
			_attach_airlock_door_collider(out_leaf, "OuterDoorCollider")
			outer_hatch = out_leaf

		inner_beacon_mi = airlock_glb.find_child("InnerStatusBeacon", true, false) as MeshInstance3D
		outer_beacon_mi = airlock_glb.find_child("OuterStatusBeacon", true, false) as MeshInstance3D

	# Graceful fallback pivots if GLB ever unavailable
	if inner_hatch == null:
		inner_hatch = Node3D.new()
		inner_hatch.name = "InnerDoorLeaf"
		inner_hatch.position = Vector3(0.0, ftop + 1.07, 5.88)
		doors_root.add_child(inner_hatch)
		_attach_airlock_door_collider(inner_hatch, "InnerDoorCollider")
	if outer_hatch == null:
		outer_hatch = Node3D.new()
		outer_hatch.name = "OuterDoorLeaf"
		outer_hatch.position = Vector3(0.0, ftop + 1.07, 8.32)
		doors_root.add_child(outer_hatch)
		_attach_airlock_door_collider(outer_hatch, "OuterDoorCollider")

	# --- 2. EXACT STRUCTURAL LAYER-1 COLLIDERS (ZERO DOUBLE VISUAL GEOMETRY!) ---
	# Preserves unobstructed 1.40 x 2.14 m doorways (x in [-0.70, +0.70], y in [0.19, 2.33]),
	# porch + 8.2971-deg ramp, walkable y = 2.680 m vaulted roof crown, and AirlockHandrailCollider_W/E!
	var col_body := StaticBody3D.new()
	col_body.name = "AirlockColliders"
	col_body.collision_layer = 1
	col_body.collision_mask = 0
	st_root.add_child(col_body)

	var deck_h := ftop + 0.02 # 0.21 m down to Mars grade (-0.02)
	var porch_z0 := outer_z1 # 8.66
	var porch_z1 := 9.72
	var porch_w := 2.90
	# Chamber floor slab (z = 5.50..8.66, top y = 0.19) & exterior porch deck (z = 8.66..9.72, top y = 0.19)
	_add_airlock_collider_box(col_body, "ChamberFloorCol", Vector3(ch_hw * 2.0 + 0.40, deck_h, outer_z1 - wall_in_z), Vector3(0.0, ftop - deck_h * 0.5, (wall_in_z + outer_z1) * 0.5))
	_add_airlock_collider_box(col_body, "PorchDeckCol", Vector3(porch_w, deck_h, porch_z1 - porch_z0), Vector3(0.0, ftop - deck_h * 0.5, (porch_z0 + porch_z1) * 0.5))

	# Smooth sloped 8.2971-deg access ramp (z = 9.72..11.16, top y = 0.19 -> -0.02)
	var ramp_run := 1.44
	var ramp_drop := ftop + 0.02 # 0.21 m
	var ramp_len := sqrt(ramp_run * ramp_run + ramp_drop * ramp_drop)
	var ramp_ang := atan2(ramp_drop, ramp_run) # 8.2971 deg
	var ramp_t := 0.10
	var ramp_zc := porch_z1 + ramp_run * 0.5 # 10.44 m
	var ramp_yc := (ftop - 0.02) * 0.5 - ramp_t * 0.5 * cos(ramp_ang)
	_add_airlock_collider_box(col_body, "RampDeckCol", Vector3(2.30, ramp_t, ramp_len), Vector3(0.0, ramp_yc, ramp_zc), Vector3(ramp_ang, 0.0, 0.0))

	# Inner bulkhead jambs & header (z = 5.50..5.80; clear opening x in [-0.70..+0.70], y in [0.19..2.33])
	var liner_d := WALL_T + 0.096
	_add_airlock_collider_box(col_body, "InnerJambW", Vector3(0.12, 2.26, liner_d), Vector3(-0.76, ftop + 1.13, wall_mid_z))
	_add_airlock_collider_box(col_body, "InnerJambE", Vector3(0.12, 2.26, liner_d), Vector3(0.76, ftop + 1.13, wall_mid_z))
	_add_airlock_collider_box(col_body, "InnerHeader", Vector3(1.64, 0.18, liner_d), Vector3(0.0, ftop + 2.23, wall_mid_z))
	_add_airlock_collider_box(col_body, "InnerWingE", Vector3(0.95, 2.18, 0.08), Vector3(1.175, ftop + 1.09, ch_z0 + 0.04))

	# Outer bulkhead wings, jambs & header (z = 8.40..8.66; clear opening x in [-0.70..+0.70], y in [0.19..2.33])
	_add_airlock_collider_box(col_body, "OuterWingW", Vector3(1.09, 2.26, 0.28), Vector3(-1.245, ftop + 1.13, outer_mid))
	_add_airlock_collider_box(col_body, "OuterWingE", Vector3(1.09, 2.26, 0.28), Vector3(1.245, ftop + 1.13, outer_mid))
	_add_airlock_collider_box(col_body, "OuterHeader", Vector3(1.64, 0.34, 0.28), Vector3(0.0, ftop + 2.31, outer_mid))

	# Chamber side pressure walls, armored West door pockets & exterior East COPV rack guard
	_add_airlock_collider_box(col_body, "ChamberWallE", Vector3(0.14, 2.18, 2.86), Vector3(ch_hw + 0.07, ftop + 1.09, ch_zc + 0.13))
	_add_airlock_collider_box(col_body, "ChamberWallW", Vector3(0.14, 2.18, 2.24), Vector3(-ch_hw - 0.07, ftop + 1.09, ch_zc))
	_add_airlock_collider_box(col_body, "DoorPocketInnerW", Vector3(0.64, 2.18, 0.26), Vector3(-ch_hw - 0.33, ftop + 1.09, 5.88))
	_add_airlock_collider_box(col_body, "DoorPocketOuterW", Vector3(0.64, 2.18, 0.26), Vector3(-ch_hw - 0.33, ftop + 1.09, 8.32))
	_add_airlock_collider_box(col_body, "CopvRackGuardE", Vector3(0.45, 2.02, 2.02), Vector3(ch_hw + 0.365, ftop + 1.01, 7.22))

	# Vaulted aerospace roof colliders (exact walkable flat crown top y = 2.680 m + 15-deg sloped shoulders)
	var roof_len := 2.94
	var roof_zc := 7.23
	_add_airlock_collider_box(col_body, "RoofCrownCol", Vector3(1.90, 0.14, roof_len), Vector3(0.0, ftop + 2.42, roof_zc))
	for sx: float in [-1.0, 1.0]:
		_add_airlock_collider_box(col_body, "RoofShoulderCol_%s" % ("W" if sx < 0.0 else "E"), Vector3(1.06, 0.13, roof_len), Vector3(sx * 1.38, ftop + 2.34, roof_zc), Vector3(0.0, 0.0, -sx * deg_to_rad(15.0)))

	# Subtle non-blocking interior West suit-donning bench collider (x in [-1.64..-1.28], central walkway [-1.28..+1.65] 100% open!)
	_add_airlock_collider_box(col_body, "InteriorSuitBenchCol", Vector3(0.36, 0.46, 1.54), Vector3(-ch_hw + 0.19, ftop + 0.23, ch_zc))

	# Exact West & East layer-1 walkable handrail assemblies (x = +-1.240, porch top y = 1.310, ramp midpoint y = 1.205)
	var rail_h := 1.12
	var rail_col_w := 0.20
	var ramp_col_h := rail_h * cos(ramp_ang) + 0.06
	var ramp_up := Vector3(0.0, cos(ramp_ang), sin(ramp_ang))
	for sx: float in [-1.0, 1.0]:
		var rx := sx * 1.24
		var rail_body := StaticBody3D.new()
		rail_body.name = "AirlockHandrailCollider_%s" % ("W" if sx < 0.0 else "E")
		rail_body.collision_layer = 1
		rail_body.collision_mask = 0
		st_root.add_child(rail_body)

		var porch_cs := CollisionShape3D.new()
		porch_cs.name = "PorchRailCol"
		var porch_box := BoxShape3D.new()
		porch_box.size = Vector3(rail_col_w, rail_h, (porch_z1 - porch_z0) + 0.04)
		porch_cs.shape = porch_box
		porch_cs.position = Vector3(rx, ftop + rail_h * 0.5, (porch_z0 + porch_z1) * 0.5)
		rail_body.add_child(porch_cs)

		var ramp_cs := CollisionShape3D.new()
		ramp_cs.name = "RampRailCol"
		var ramp_box := BoxShape3D.new()
		ramp_box.size = Vector3(rail_col_w, ramp_col_h, ramp_len + 0.04)
		ramp_cs.shape = ramp_box
		var ramp_top_mid := Vector3(rx, (ftop - 0.02) * 0.5 + rail_h, ramp_zc)
		ramp_cs.position = ramp_top_mid - ramp_up * (ramp_col_h * 0.5)
		ramp_cs.rotation = Vector3(ramp_ang, 0.0, 0.0)
		rail_body.add_child(ramp_cs)

	# --- 3. DYNAMIC CHAMBER LUMINAIRE (seated in GLB recessed ceiling trough), PER-HAB BEACONS & LIVE READOUTS ---
	var chamber_tube_mat := StandardMaterial3D.new()
	chamber_tube_mat.albedo_color = Color.WHITE
	chamber_tube_mat.emission_enabled = true
	chamber_tube_mat.emission = Color(0.95, 0.98, 1.0)
	chamber_tube_mat.emission_energy_multiplier = 1.75
	chamber_tube_mat.roughness = 0.25
	var c_tube := MeshInstance3D.new()
	c_tube.name = "ChamberLuminaireTube"
	var c_cyl := CylinderMesh.new()
	c_cyl.top_radius = 0.026
	c_cyl.bottom_radius = 0.026
	c_cyl.height = 1.18
	c_cyl.radial_segments = 14
	c_tube.mesh = c_cyl
	c_tube.material_override = chamber_tube_mat
	c_tube.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	c_tube.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	c_tube.position = Vector3(0.0, ftop + 2.32, ch_zc)
	c_tube.rotation = Vector3(PI * 0.5, 0.0, 0.0)
	ctrl.add_child(c_tube)

	# Warm crisp vestibule OmniLight3D right beneath the GLB recessed ceiling luminaire
	var chamber_light := _omni_fixture_light(ctrl, Vector3(0.0, ftop + 2.12, ch_zc), 6.0, 1.20, Color(0.98, 0.96, 0.93))
	chamber_light.shadow_blur = 1.6
	chamber_light.shadow_normal_bias = 0.14
	chamber_light.distance_fade_begin = 20.0
	chamber_light.distance_fade_length = 4.0
	chamber_light.distance_fade_shadow = 26.0 # always >= begin+length+2 so airlock light never bleeds through closed bulkhead at range

	# Per-hab duplicated emissive materials driving the GLB's InnerStatusBeacon & OuterStatusBeacon independently
	var inner_led_mat := _make_airlock_beacon_mat(inner_beacon_mi)
	var outer_led_mat := _make_airlock_beacon_mat(outer_beacon_mi)

	# --- 4. INTERACTIVE AIRLOCK CONTROLS ALIGNED TO GLB CONSOLES (ZERO OVERLAPPING BOX MESHES!) ---
	# 4a. Hab-side console (GLB face at x=+1.16, y=ftop+1.38, z=5.438 facing South -Z into living deck)
	var con_x := 1.16
	var hab_readout := Label3D.new()
	hab_readout.name = "HabAirlockReadout"
	hab_readout.text = "101.3 kPa · READY"
	hab_readout.font_size = 24
	hab_readout.pixel_size = 0.0012
	hab_readout.outline_size = 3
	hab_readout.position = Vector3(con_x, ftop + 1.65, wall_in_z - 0.070)
	hab_readout.rotation = Vector3(0.0, PI, 0.0)
	ctrl.add_child(hab_readout)
	_add_airlock_button(ctrl, ctrl, "hab_side", Vector3(con_x, ftop + 1.38, wall_in_z - 0.065), Vector3(0.38, 0.50, 0.16), Vector3(PI * 0.5, 0.0, 0.0), btn_grn_m, 0.034, false)

	# 4b. Interior Chamber "CHAMBER EQUALIZER" panel (GLB face at x=1.572, z=7.20 facing West -X)
	# Two separated interactive zones aligned directly over the GLB's green "TO HAB" (z=7.08) & amber "MARS EVA" (z=7.32) switches!
	var ch_con_x := ch_hw - 0.082 # 1.568 m (flush just inside GLB panel face 1.572 m)
	var chamber_readout := Label3D.new()
	chamber_readout.name = "ChamberAirlockReadout"
	chamber_readout.text = "101.3 kPa\nHAB PRESS\nINNER READY"
	chamber_readout.font_size = 22
	chamber_readout.pixel_size = 0.0012
	chamber_readout.outline_size = 3
	chamber_readout.position = Vector3(ch_con_x, ftop + 1.78, ch_zc + 0.10)
	chamber_readout.rotation = Vector3(0.0, -PI * 0.5, 0.0)
	ctrl.add_child(chamber_readout)
	_add_airlock_button(ctrl, ctrl, "to_hab", Vector3(ch_con_x, ftop + 1.18, ch_zc - 0.02), Vector3(0.16, 0.26, 0.23), Vector3(0.0, 0.0, PI * 0.5), btn_grn_m, 0.034, false)
	_add_airlock_button(ctrl, ctrl, "to_eva", Vector3(ch_con_x, ftop + 1.18, ch_zc + 0.22), Vector3(0.16, 0.26, 0.23), Vector3(0.0, 0.0, PI * 0.5), btn_amb_m, 0.034, false)

	# 4c. Exterior Mars backlit keypad (GLB face at x=+1.14, y=ftop+1.38, z=8.734 facing North +Z toward Mars)
	var ext_con_x := 1.14
	var ext_con_z := outer_z1 + 0.074 # 8.734 m
	var mars_readout := Label3D.new()
	mars_readout.name = "MarsAirlockReadout"
	mars_readout.text = "HAB PRESS · CYCLE"
	mars_readout.font_size = 24
	mars_readout.pixel_size = 0.0012
	mars_readout.outline_size = 3
	mars_readout.position = Vector3(ext_con_x, ftop + 1.67, ext_con_z + 0.012)
	ctrl.add_child(mars_readout)
	_add_airlock_button(ctrl, ctrl, "mars_side", Vector3(ext_con_x, ftop + 1.38, ext_con_z + 0.006), Vector3(0.38, 0.52, 0.16), Vector3(PI * 0.5, 0.0, 0.0), btn_amb_m, 0.034, false)

	ctrl.call("setup", inner_hatch, Vector3(-1.42, 0.0, 0.0), outer_hatch, Vector3(-1.42, 0.0, 0.0), chamber_light, chamber_tube_mat, inner_led_mat, outer_led_mat, chamber_readout, hab_readout, mars_readout)
	_cur_hab_doors["airlock"] = ctrl
	_airlock_dimmables.append({
		"ctrl": ctrl,
		"light": chamber_light,
		"tube_mat": chamber_tube_mat,
		"hab": _cur_hab_tag,
	})

	# --- 5. HAB-SIDE DUST-TRAP MAT, BOOT BENCH & SUIT-SCRUBBER LOCKER (inside living room z <= 5.41) ---
	_prop_pbr_box(Vector3(1.76, 0.018, 0.70), jamb_m, Vector3(0.0, ftop + 0.009, 5.06), st_root, false, false)
	for gi in range(6):
		var gz := 4.78 + float(gi) * 0.11
		_prop_pbr_box(Vector3(1.64, 0.022, 0.045), frame_m, Vector3(0.0, ftop + 0.012, gz), st_root, false, false)

	_prop_pbr_box(Vector3(0.86, 0.044, 0.36), wood_m, Vector3(-1.55, ftop + 0.44, 5.26), st_root, true, true)
	for bx: float in [-1.92, -1.18]:
		_prop_pbr_box(Vector3(0.04, 0.42, 0.32), frame_m, Vector3(bx, ftop + 0.21, 5.26), st_root, false, false)
	_prop_pbr_box(Vector3(0.78, 0.025, 0.28), frame_m, Vector3(-1.55, ftop + 0.14, 5.26), st_root, false, false)
	_prop_pbr_box(Vector3(0.52, 1.55, 0.32), frame_m, Vector3(1.72, ftop + 0.78, 5.32), st_root, true, true)
	_prop_pbr_box(Vector3(0.46, 1.44, 0.02), door_m, Vector3(1.72, ftop + 0.78, 5.15), st_root, false, false)
	_add_bar_handle(st_root, Vector3(1.54, ftop + 0.92, 5.14), 0.22, "y", Vector3(0.0, 0.0, -1.0), bolt_m, 0.008)
	_add_wall_plaque(st_root, Vector3(-1.24, ftop + 1.54, wall_in_z - 0.005), PI, "EVA-01", "AIRLOCK", Color(0.76, 0.56, 0.24))

func _add_hygiene_pod(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	door_on_plus_x: bool,
	door_z: float,
	title: String,
	y0: float,
	h: float,
	fixtures_parent: Node3D = null,
	is_empty: bool = false
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, Color(0.45, 0.48, 0.51), 1)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var floor_top := y0 + FLOOR_T * 0.5
	var t2 := WALL_T * 0.5
	var door_x := x1 if door_on_plus_x else x0
	var hyg_door := _add_prefab_door(parent, Vector2(door_x, door_z), floor_top, 1.0, 2.10, "SLIDE", "x", 1.0)
	_cur_hab_doors[title.to_lower().replace(" ", "_")] = hyg_door
	_fillet_room_corners(x0, x1, z0, z1, y0, h + ROOF_WALL_EXTRA_H, true, true, part_z0, true)

	var fx_p := fixtures_parent if fixtures_parent != null else parent
	# Wrapper container shields toggleable hygiene VFX (vanity stream, shower spray, hung towel)
	# from direct-child PVS visibility overwrites while preserving full outdoor PVS culling!
	var pod_suffix := "hyg_e" if door_on_plus_x else "hyg_w"
	var hyg_fx_wrap := Node3D.new()
	hyg_fx_wrap.name = "HygieneInteractiveFX_" + ("E" if door_on_plus_x else "W")
	fx_p.add_child(hyg_fx_wrap)

	# 3-zone hygiene split: South = Shower (-5.1..-3.35), Center = Sink/Mirror (-3.35..-1.25), North = Toilet (-1.25..+0.15)
	const SHOWER_Z := -3.35
	const TOILET_Z := -1.25
	var wet_wall_x := (x0 + t2) if door_on_plus_x else (x1 - t2)
	var corr_wall_x := (x1 - t2) if door_on_plus_x else (x0 + t2)
	var to_corr := 1.0 if door_on_plus_x else -1.0
	var mid_x := (wet_wall_x + corr_wall_x) * 0.5

	var shower_door := _add_hygiene_stall_divider(fx_p, wet_wall_x, corr_wall_x, to_corr, SHOWER_Z, 1.0, floor_top, true)
	var toilet_door := _add_hygiene_stall_divider(fx_p, wet_wall_x, corr_wall_x, to_corr, TOILET_Z, -1.0, floor_top, false)

	# Shared materials for fallback primitives & vestibule robe peg / hung bath towel
	var chrome_m := _pbr_mat("brushed_steel", Color(0.76, 0.79, 0.82))
	var van_cab_m := _pbr_mat("powdercoat", Color(0.32, 0.35, 0.38))
	var van_top_m := _pbr_mat("ceramic", Color(0.72, 0.70, 0.67))
	var porcelain_m := _pbr_mat("ceramic", Color(0.84, 0.85, 0.86))
	var basin_in_m := _pbr_mat("ceramic", Color(0.24, 0.26, 0.29))
	var towel_m := _pbr_mat("knit", Color(0.56, 0.62, 0.66))
	var paper_m := _pbr_mat("paper_pages", Color(0.92, 0.91, 0.88))

	# Live planar aerospace mirror (fits cleanly inside HeroVanityUnit's 0.92 x 0.72 mirror aperture!)
	var mir_w := 0.92
	var mir_h := 0.72
	var mir_yc := floor_top + 1.52
	var mirror_node: Node3D = PlanarMirrorScript.new()
	mirror_node.name = "VanityMirror_" + ("E" if to_corr > 0.0 else "W")
	mirror_node.position = Vector3(wet_wall_x + to_corr * 0.032, mir_yc, door_z)
	mirror_node.rotation.y = (PI * 0.5) if to_corr > 0.0 else (-PI * 0.5)
	mirror_node.call("setup", Vector2(mir_w, mir_h), 400, 5.5)
	fx_p.add_child(mirror_node)

	# Animated vanity gooseneck water stream & shower rainhead cascading spray (hidden by default!)
	var vanity_stream := HabFixturesControllerScript.build_faucet_stream_node(
		"VanityFaucetStream",
		Vector3(wet_wall_x + to_corr * 0.200, floor_top + 1.040, door_z),
		0.205
	)
	hyg_fx_wrap.add_child(vanity_stream)
	_mark_subtree_no_batch(vanity_stream)

	var shower_spray := HabFixturesControllerScript.build_shower_spray_node(
		"ShowerSprayRoot",
		Vector3(wet_wall_x + to_corr * 0.350, floor_top + 1.935, -4.25),
		1.925
	)
	hyg_fx_wrap.add_child(shower_spray)
	_mark_subtree_no_batch(shower_spray)

	# Chrome vestibule robe/towel peg right beside shower entrance + hidden-by-default draped waffle bath towel
	var peg_z := -3.02
	var peg_y := floor_top + 1.48
	_prop_cyl(0.028, 0.028, 0.010, chrome_m, Vector3(corr_wall_x - to_corr * 0.006, peg_y, peg_z), fx_p, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	_prop_cyl(0.008, 0.008, 0.064, chrome_m, Vector3(corr_wall_x - to_corr * 0.038, peg_y, peg_z), fx_p, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_prop_cyl(0.014, 0.011, 0.026, chrome_m, Vector3(corr_wall_x - to_corr * 0.068, peg_y + 0.008, peg_z), fx_p, Vector3.ZERO, false, 10)
	var hung_towel := Node3D.new()
	hung_towel.name = "ShowerHungTowel"
	hung_towel.position = Vector3(corr_wall_x - to_corr * 0.062, peg_y, peg_z)
	hung_towel.visible = false
	hyg_fx_wrap.add_child(hung_towel)
	var towel_dyn_m := towel_m.duplicate(false) as StandardMaterial3D
	towel_dyn_m.albedo_color = Color(0.84, 0.82, 0.78)
	var towel_hem_m := towel_m.duplicate(false) as StandardMaterial3D
	towel_hem_m.albedo_color = Color(0.70, 0.68, 0.65)
	hung_towel.set_meta("towel_mat", towel_dyn_m)
	hung_towel.set_meta("towel_hem_mat", towel_hem_m)
	var t_loop_mesh := _mesh_superellipsoid(Vector3(0.044, 0.11, 0.088), 0.50, 0.45, false, 12, 8)
	var t_body_mesh := _mesh_superellipsoid(Vector3(0.048, 0.60, 0.21), 0.48, 0.42, false, 14, 8)
	var t_pleat_mesh := _mesh_superellipsoid(Vector3(0.036, 0.57, 0.075), 0.55, 0.50, false, 10, 6)
	var t_hem_mesh := _mesh_superellipsoid(Vector3(0.052, 0.044, 0.22), 0.35, 0.35, false, 12, 6)
	_prop_mesh(t_loop_mesh, towel_dyn_m, Vector3(0.0, -0.042, 0.0), hung_towel, Vector3.ZERO, false)
	_prop_mesh(t_body_mesh, towel_dyn_m, Vector3(-to_corr * 0.004, -0.345, 0.0), hung_towel, Vector3.ZERO, false)
	_prop_mesh(t_pleat_mesh, towel_dyn_m, Vector3(-to_corr * 0.012, -0.355, -0.068), hung_towel, Vector3.ZERO, false)
	_prop_mesh(t_pleat_mesh, towel_dyn_m, Vector3(-to_corr * 0.010, -0.365, 0.068), hung_towel, Vector3.ZERO, false)
	_prop_mesh(t_hem_mesh, towel_hem_m, Vector3(-to_corr * 0.005, -0.565, 0.0), hung_towel, Vector3.ZERO, false)
	_mark_subtree_no_batch(hung_towel)

	# Hero Hygiene Suite GLB (shared via GlbAssetCache across all 12 pods H1–H6, ZERO negative scaling!)
	var lid_pivot: Node3D = null
	var hyg_glb: Node3D = null
	var hero_exists := ResourceLoader.exists(FURN_GLB_HYGIENE_HERO) or FileAccess.file_exists(FURN_GLB_HYGIENE_HERO) or FileAccess.file_exists(ProjectSettings.globalize_path(FURN_GLB_HYGIENE_HERO))
	if hero_exists:
		hyg_glb = GlbAssetCacheScript.instantiate_glb(FURN_GLB_HYGIENE_HERO, GlbAssetCacheScript.DEFAULT_MAX_TEXTURE_DIM)
	if hyg_glb != null:
		hyg_glb.name = "HeroHygieneSuite_" + ("E" if door_on_plus_x else "W")
		fx_p.add_child(hyg_glb)
		var hero_rot_y := 0.0 if to_corr > 0.0 else PI

		var hero_vanity := hyg_glb.find_child("HeroVanityUnit", true, false) as Node3D
		if hero_vanity != null:
			hero_vanity.position = Vector3(wet_wall_x, floor_top, door_z)
			hero_vanity.rotation = Vector3(0.0, hero_rot_y, 0.0)
			for opt_v: String in ["VanityProps_Optional", "HandTowel_Optional"]:
				var onode := hero_vanity.find_child(opt_v, true, false) as Node3D
				if onode != null:
					onode.visible = not is_empty

		var hero_shower := hyg_glb.find_child("HeroShowerUnit", true, false) as Node3D
		if hero_shower != null:
			hero_shower.position = Vector3(wet_wall_x, floor_top, -4.25)
			hero_shower.rotation = Vector3(0.0, hero_rot_y, 0.0)
			var sh_opt := hero_shower.find_child("ShowerProps_Optional", true, false) as Node3D
			if sh_opt != null:
				sh_opt.visible = not is_empty

		var hero_toilet := hyg_glb.find_child("HeroVacuumToilet", true, false) as Node3D
		if hero_toilet != null:
			hero_toilet.position = Vector3(wet_wall_x, floor_top, -0.55)
			hero_toilet.rotation = Vector3(0.0, hero_rot_y, 0.0)
			var tp_opt := hero_toilet.find_child("ToiletPaper_Optional", true, false) as Node3D
			if tp_opt != null:
				tp_opt.visible = not is_empty
			lid_pivot = hero_toilet.find_child("ToiletLid_Hero", true, false) as Node3D

		_mark_subtree_no_batch(hyg_glb)
		_disable_glass_shadows_recursive(hyg_glb)

		# Clean Layer-1 solid colliders for Hero Vanity (0.50 x 0.86 x 1.20) & Hero Vacuum Toilet (0.64 x 0.85 x 0.48)
		var hyg_col_body := StaticBody3D.new()
		hyg_col_body.name = "HeroHygieneColliders_" + ("E" if door_on_plus_x else "W")
		hyg_col_body.collision_layer = 1
		hyg_col_body.collision_mask = 0
		fx_p.add_child(hyg_col_body)
		for hc_def: Array in [
			[Vector3(0.50, 0.86, 1.20), Vector3(wet_wall_x + to_corr * 0.25, floor_top + 0.43, door_z)],
			[Vector3(0.64, 0.85, 0.48), Vector3(wet_wall_x + to_corr * 0.32, floor_top + 0.425, -0.55)],
		]:
			var hcs := CollisionShape3D.new()
			var hbs := BoxShape3D.new()
			hbs.size = hc_def[0]
			hcs.shape = hbs
			hcs.position = hc_def[1]
			hyg_col_body.add_child(hcs)
	else:
		# Graceful procedural fallback if hab_hygiene_hero.glb is absent
		var fix_x := wet_wall_x + to_corr * 0.25
		_prop_pbr_box(Vector3(0.46, 0.46, 1.12), van_cab_m, Vector3(fix_x, floor_top + 0.60, door_z), fx_p, true, true)
		_prop_pbr_box(Vector3(0.50, 0.045, 1.18), van_top_m, Vector3(fix_x, floor_top + 0.85, door_z), fx_p, true, true)
		var basin_mesh := _mesh_superellipsoid(Vector3(0.34, 0.016, 0.48), 0.55, 0.55, false, 14, 6)
		_prop_mesh(basin_mesh, basin_in_m, Vector3(fix_x + to_corr * 0.02, floor_top + 0.870, door_z), fx_p, Vector3.ZERO, false)
		_prop_cyl(0.020, 0.024, 0.016, chrome_m, Vector3(wet_wall_x + to_corr * 0.07, floor_top + 0.882, door_z), fx_p, Vector3.ZERO, false, 12)
		_prop_cyl(0.012, 0.013, 0.21, chrome_m, Vector3(wet_wall_x + to_corr * 0.07, floor_top + 0.985, door_z), fx_p, Vector3.ZERO, false, 12)
		_prop_cyl(0.011, 0.011, 0.14, chrome_m, Vector3(wet_wall_x + to_corr * 0.135, floor_top + 1.085, door_z), fx_p, Vector3(0.0, 0.0, PI * 0.5), false, 12)
		_prop_cyl(0.011, 0.013, 0.055, chrome_m, Vector3(wet_wall_x + to_corr * 0.20, floor_top + 1.055, door_z), fx_p, Vector3.ZERO, false, 12)
		var frame_t := 0.032
		_prop_pbr_box(Vector3(0.020, mir_h + frame_t * 2.0, mir_w + frame_t * 2.0), van_cab_m, Vector3(wet_wall_x + to_corr * 0.014, mir_yc, door_z), fx_p, false, false)
		_prop_pbr_box(Vector3(0.036, frame_t, mir_w + frame_t * 2.0), chrome_m, Vector3(wet_wall_x + to_corr * 0.024, mir_yc + (mir_h + frame_t) * 0.5, door_z), fx_p, false, false)
		_prop_pbr_box(Vector3(0.036, frame_t, mir_w + frame_t * 2.0), chrome_m, Vector3(wet_wall_x + to_corr * 0.024, mir_yc - (mir_h + frame_t) * 0.5, door_z), fx_p, false, false)
		_prop_pbr_box(Vector3(0.036, mir_h, frame_t), chrome_m, Vector3(wet_wall_x + to_corr * 0.024, mir_yc, door_z - (mir_w + frame_t) * 0.5), fx_p, false, false)
		_prop_pbr_box(Vector3(0.036, mir_h, frame_t), chrome_m, Vector3(wet_wall_x + to_corr * 0.024, mir_yc, door_z + (mir_w + frame_t) * 0.5), fx_p, false, false)
		_add_bar_handle(fx_p, Vector3(wet_wall_x + to_corr * 0.012, floor_top + 0.96, door_z - 0.74), 0.44, "z", Vector3(to_corr, 0.0, 0.0), chrome_m, 0.010)
		if not is_empty:
			var towel_mesh := _mesh_superellipsoid(Vector3(0.048, 0.34, 0.28), 0.45, 0.38, false, 12, 8)
			_prop_mesh(towel_mesh, towel_m, Vector3(wet_wall_x + to_corr * 0.065, floor_top + 0.80, door_z - 0.74), fx_p, Vector3.ZERO, false)
		_prop_pbr_box(Vector3(0.060, 1.72, 0.16), chrome_m, Vector3(wet_wall_x + to_corr * 0.036, floor_top + 1.12, -4.25), fx_p, false, false)
		_prop_cyl(0.034, 0.036, 0.042, chrome_m, Vector3(wet_wall_x + to_corr * 0.085, floor_top + 1.10, -4.25), fx_p, Vector3(0.0, 0.0, PI * 0.5), false, 14)
		_prop_cyl(0.013, 0.013, 0.34, chrome_m, Vector3(wet_wall_x + to_corr * 0.20, floor_top + 1.98, -4.25), fx_p, Vector3(0.0, 0.0, PI * 0.5), false, 12)
		_prop_cyl(0.095, 0.105, 0.022, chrome_m, Vector3(wet_wall_x + to_corr * 0.35, floor_top + 1.95, -4.25), fx_p, Vector3.ZERO, false, 18)
		_prop_pbr_box(Vector3(0.14, 0.024, 0.34), van_cab_m, Vector3(wet_wall_x + to_corr * 0.08, floor_top + 1.18, -3.72), fx_p, false, false)
		if not is_empty:
			_prop_cyl(0.026, 0.028, 0.13, porcelain_m, Vector3(wet_wall_x + to_corr * 0.08, floor_top + 1.26, -3.65), fx_p, Vector3.ZERO, false, 12)
			_prop_cyl(0.022, 0.024, 0.10, towel_m, Vector3(wet_wall_x + to_corr * 0.08, floor_top + 1.24, -3.79), fx_p, Vector3.ZERO, false, 12)
		_prop_pbr_box(Vector3(0.46, 0.012, 0.46), van_cab_m, Vector3(mid_x, floor_top + 0.006, -4.25), fx_p, false, false)
		for di in range(4):
			_prop_pbr_box(Vector3(0.38, 0.015, 0.03), chrome_m, Vector3(mid_x, floor_top + 0.009, -4.40 + float(di) * 0.10), fx_p, false, false)
		_prop_pbr_box(Vector3(0.22, 0.82, 0.42), van_cab_m, Vector3(wet_wall_x + to_corr * 0.12, floor_top + 0.41, -0.55), fx_p, true, true)
		_prop_pbr_box(Vector3(0.024, 0.08, 0.14), chrome_m, Vector3(wet_wall_x + to_corr * 0.23, floor_top + 0.74, -0.55), fx_p, false, false)
		_prop_cyl(0.145, 0.175, 0.34, porcelain_m, Vector3(wet_wall_x + to_corr * 0.38, floor_top + 0.17, -0.55), fx_p, Vector3.ZERO, false, 18)
		var rim_mesh := _mesh_superellipsoid(Vector3(0.46, 0.095, 0.39), 0.65, 0.65, false, 16, 8)
		var bowl_cav_mesh := _mesh_superellipsoid(Vector3(0.28, 0.012, 0.22), 0.60, 0.60, false, 14, 6)
		var lid_mesh := _mesh_superellipsoid(Vector3(0.38, 0.032, 0.35), 0.55, 0.60, false, 16, 8)
		_prop_mesh(rim_mesh, porcelain_m, Vector3(wet_wall_x + to_corr * 0.40, floor_top + 0.365, -0.55), fx_p, Vector3.ZERO, false, Vector3(0.42, 0.42, 0.38))
		_prop_mesh(bowl_cav_mesh, basin_in_m, Vector3(wet_wall_x + to_corr * 0.435, floor_top + 0.411, -0.55), fx_p, Vector3.ZERO, false)
		var lid_mount := Node3D.new()
		lid_mount.name = "ToiletLid_Mount"
		lid_mount.position = Vector3(wet_wall_x + to_corr * 0.268, floor_top + 0.432, -0.55)
		lid_mount.rotation.y = 0.0 if to_corr > 0.0 else PI
		fx_p.add_child(lid_mount)
		for hz: float in [-0.085, 0.085]:
			_prop_cyl(0.010, 0.010, 0.026, chrome_m, Vector3(0.0, -0.008, hz), lid_mount, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
		lid_pivot = Node3D.new()
		lid_pivot.name = "ToiletLid_Pivot"
		lid_mount.add_child(lid_pivot)
		_prop_mesh(lid_mesh, porcelain_m, Vector3(0.178, 0.003, 0.0), lid_pivot, Vector3.ZERO, false)
		_mark_subtree_no_batch(lid_mount)
		_add_bar_handle(fx_p, Vector3(wet_wall_x + to_corr * 0.015, floor_top + 0.84, -0.55), 0.66, "z", Vector3(to_corr, 0.0, 0.0), chrome_m, 0.016)
		if not is_empty:
			_prop_cyl(0.056, 0.056, 0.11, paper_m, Vector3(wet_wall_x + to_corr * 0.075, floor_top + 0.66, -0.14), fx_p, Vector3(PI * 0.5, 0.0, 0.0), false, 14)

	if _fixtures_ctrl != null and not _cur_hab_tag.is_empty():
		var pod_key := "%s:%s" % [_cur_hab_tag, pod_suffix]
		_fixtures_ctrl.register_hygiene_pod(pod_key, {
			"shower_door": shower_door,
			"toilet_door": toilet_door,
			"toilet_lid_pivot": lid_pivot,
			"shower_spray_root": shower_spray,
			"shower_hung_towel": hung_towel,
			"vanity_faucet_stream": vanity_stream,
		})

func _add_hygiene_stall_divider(
	parent: Node3D,
	wet_wall_x: float,
	corr_wall_x: float,
	to_corr: float,
	div_z: float,
	vest_dir: float,
	floor_top: float,
	has_curb: bool
) -> Node3D:
	## Thin, zero-shader-cost Mars interior stall divider:
	## recycled lander-aluminum fixed bulkhead rigidly embedded into the wet wall +
	## exposed overhead steel rail with a face-mounted opaque ribbed-HDPE sliding door.
	var span_x := absf(corr_wall_x - wet_wall_x) # 1.85 m
	var div_h := 2.26 # stops shy of ceiling for shared HVAC airflow
	var wing_w := 0.94
	var panel_t := 0.044
	var alu_m := _pbr_mat("brushed_steel", Color(0.62, 0.65, 0.68))
	var alu_dk_m := _pbr_mat("brushed_steel", Color(0.48, 0.51, 0.54))
	var rail_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	var hdpe_m := _pbr_mat("powdercoat", Color(0.76, 0.77, 0.74))
	var hdpe_dk_m := _pbr_mat("powdercoat", Color(0.64, 0.65, 0.62))

	# Rigid brushed lander-aluminum fixed panel embedded 3 cm into wet wall
	var embed := 0.03
	var wing_cx := wet_wall_x + to_corr * (wing_w - embed) * 0.5
	_prop_pbr_box(Vector3(wing_w + embed, div_h, panel_t), alu_m, Vector3(wing_cx, floor_top + div_h * 0.5, div_z), parent, true, true)
	_prop_pbr_box(Vector3(0.055, div_h + 0.02, panel_t + 0.04), rail_m, Vector3(wet_wall_x + to_corr * 0.025, floor_top + div_h * 0.5, div_z), parent, false, false)
	var jamb_x := wet_wall_x + to_corr * wing_w
	_prop_pbr_box(Vector3(0.04, div_h, panel_t + 0.02), rail_m, Vector3(jamb_x, floor_top + div_h * 0.5, div_z), parent, false, false)
	for ry: float in [0.68, 1.48]:
		_prop_pbr_box(Vector3(wing_w - 0.08, 0.045, panel_t + 0.024), alu_dk_m, Vector3(wet_wall_x + to_corr * wing_w * 0.5, floor_top + ry, div_z), parent, false, false)

	# Corridor-wall strike receiver U-channel bolted into lavacrete
	var strike_w := 0.042
	_prop_pbr_box(Vector3(strike_w, div_h, panel_t + 0.035), rail_m, Vector3(corr_wall_x - to_corr * strike_w * 0.5, floor_top + div_h * 0.5, div_z), parent, true, false)

	# Exposed overhead barn-door steel rail across full room width on the vestibule face
	var track_z := div_z + vest_dir * (panel_t * 0.5 + 0.044)
	var track_y := floor_top + 2.10
	_prop_pbr_box(Vector3(span_x, 0.048, 0.036), rail_m, Vector3((wet_wall_x + corr_wall_x) * 0.5, track_y, track_z), parent, false, false)

	# Clear doorway opening between fixed aluminum wing and corridor strike channel (~0.87 m)
	var clear_x0 := jamb_x
	var clear_x1 := corr_wall_x - to_corr * strike_w
	var door_cx := (clear_x0 + clear_x1) * 0.5
	var clear_w := absf(clear_x1 - clear_x0)

	if has_curb:
		_prop_pbr_box(Vector3(clear_w, 0.055, 0.075), alu_dk_m, Vector3(door_cx, floor_top + 0.028, div_z), parent, false, false)

	# Face-mounted textured opaque ribbed-HDPE sliding door hung from cylindrical steel roller wheels
	var leaf_w := clear_w + 0.07
	var leaf_h := 2.00
	var leaf_t := 0.034
	var door_node: Node3D = SlideDoorScript.new()
	door_node.name = "StallSlideDoor"
	door_node.open_seconds = 0.45
	door_node.position = Vector3(door_cx, floor_top + 0.05 + leaf_h * 0.5, track_z)
	parent.add_child(door_node)
	var leaf := _prop_pbr_box(Vector3(leaf_w, leaf_h, leaf_t), hdpe_m, Vector3.ZERO, door_node, true, true)
	leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	leaf.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
	for by: float in [-0.58, 0.0, 0.58]:
		_prop_pbr_box(Vector3(leaf_w - 0.05, 0.035, leaf_t + 0.012), hdpe_dk_m, Vector3(0.0, by, 0.0), leaf, false, false)
	var handle_x := to_corr * (clear_w * 0.5 - 0.10)
	for face: float in [-1.0, 1.0]:
		_add_bar_handle(leaf, Vector3(handle_x, -0.04, face * leaf_t * 0.5), 0.26, "y", Vector3(0.0, 0.0, face), rail_m, 0.009)
	for hx: float in [-leaf_w * 0.34, leaf_w * 0.34]:
		_prop_pbr_box(Vector3(0.04, 0.14, leaf_t + 0.018), rail_m, Vector3(hx, leaf_h * 0.5 + 0.02, 0.0), leaf, false, false)
		_prop_cyl(0.030, 0.030, 0.050, alu_dk_m, Vector3(hx, leaf_h * 0.5 + 0.07, 0.0), leaf, Vector3(PI * 0.5, 0.0, 0.0), false, 14)
	# Slide toward the wet wall (-to_corr), parking directly in front of the rigid aluminum wing
	door_node.call("setup", leaf, Vector3(-to_corr, 0.0, 0.0), clear_w + 0.02, Vector3(clear_w + 0.35, 2.2, 1.15))
	return door_node

func _book_title_label(
	text: String,
	pos: Vector3,
	rot: Vector3,
	col: Color,
	parent: Node3D,
	px_size: float = 0.00105,
	f_size: int = 16
) -> void:
	## Crisp, distance-culled book title (zero draw calls when outside the berth)
	var lbl := Label3D.new()
	lbl.text = text
	lbl.font_size = f_size
	lbl.pixel_size = px_size
	lbl.modulate = col
	lbl.outline_size = 0
	lbl.shaded = true
	lbl.double_sided = false
	lbl.position = pos
	lbl.rotation = rot
	lbl.visibility_range_end = 6.5
	lbl.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	parent.add_child(lbl)

func _add_classic_book_z(
	parent: Node3D,
	x_center: float,
	shelf_top_y: float,
	z_center: float,
	bw: float,
	bh: float,
	bd: float,
	cover_col: Color,
	band_col: Color,
	title: String
) -> void:
	## Distinct public-domain hardcover with rounded buckram cloth spine, striated cream pages & metallic bands (+Z)
	var cover_m := _pbr_mat("book_cloth", cover_col)
	var board_m := _pbr_mat("book_cloth", cover_col.darkened(0.05))
	var page_m := _pbr_mat("paper_pages", Color(0.88, 0.84, 0.76))
	var band_m := _pbr_mat("brushed_brass", band_col)
	var yc := shelf_top_y + bh * 0.5
	var spine_r := bw * 0.5
	var z_spine := z_center + bd * 0.5 - spine_r * 0.65
	# Rounded cylindrical spine back + twin flat hardcover boards + striated paper page block
	_prop_cyl(spine_r, spine_r, bh, cover_m, Vector3(x_center, yc, z_spine), parent, Vector3.ZERO, false, 10)
	for sx: float in [-1.0, 1.0]:
		_prop_pbr_box(Vector3(0.004, bh, bd - spine_r * 0.65), board_m, Vector3(x_center + sx * (bw * 0.5 - 0.002), yc, z_center - spine_r * 0.32), parent, false, false)
	_prop_pbr_box(Vector3(bw - 0.009, bh - 0.010, bd - 0.012), page_m, Vector3(x_center, yc, z_center - 0.004), parent, false, false)
	# Raised metallic spine rings near head & tail
	for by: float in [-bh * 0.38, bh * 0.38]:
		_prop_cyl(spine_r + 0.0012, spine_r + 0.0012, 0.005, band_m, Vector3(x_center, yc + by, z_spine), parent, Vector3.ZERO, false, 10)
	_book_title_label(title, Vector3(x_center, yc, z_spine + spine_r + 0.002), Vector3(0.0, 0.0, -PI * 0.5), band_col.lightened(0.22), parent, 0.00092, 14)

func _add_classic_book_x(
	parent: Node3D,
	x_center: float,
	shelf_top_y: float,
	z_center: float,
	bw: float,
	bh: float,
	bd: float,
	in_dir: float,
	cover_col: Color,
	band_col: Color,
	title: String
) -> void:
	## Distinct public-domain hardcover with rounded buckram cloth spine on corner bookcase (facing in_dir along X)
	var cover_m := _pbr_mat("book_cloth", cover_col)
	var board_m := _pbr_mat("book_cloth", cover_col.darkened(0.05))
	var page_m := _pbr_mat("paper_pages", Color(0.88, 0.84, 0.76))
	var band_m := _pbr_mat("brushed_brass", band_col)
	var yc := shelf_top_y + bh * 0.5
	var spine_r := bw * 0.5
	var x_spine := x_center + in_dir * (bd * 0.5 - spine_r * 0.65)
	_prop_cyl(spine_r, spine_r, bh, cover_m, Vector3(x_spine, yc, z_center), parent, Vector3.ZERO, false, 10)
	for sz: float in [-1.0, 1.0]:
		_prop_pbr_box(Vector3(bd - spine_r * 0.65, bh, 0.004), board_m, Vector3(x_center - in_dir * (spine_r * 0.32), yc, z_center + sz * (bw * 0.5 - 0.002)), parent, false, false)
	_prop_pbr_box(Vector3(bd - 0.012, bh - 0.010, bw - 0.009), page_m, Vector3(x_center - in_dir * 0.004, yc, z_center), parent, false, false)
	for by: float in [-bh * 0.38, bh * 0.38]:
		_prop_cyl(spine_r + 0.0012, spine_r + 0.0012, 0.005, band_m, Vector3(x_spine, yc + by, z_center), parent, Vector3.ZERO, false, 10)
	var yaw := PI * 0.5 if in_dir > 0.0 else -PI * 0.5
	_book_title_label(title, Vector3(x_spine + in_dir * (spine_r + 0.002), yc, z_center), Vector3(0.0, yaw, -PI * 0.5), band_col.lightened(0.22), parent, 0.00092, 14)

func _add_flat_classic_book(
	parent: Node3D,
	pos: Vector3,
	size_xz: Vector2,
	thick: float,
	rot_y: float,
	cover_col: Color,
	ink_col: Color,
	title: String,
	author: String
) -> void:
	## Cloth hardcover classic lying flat with rounded cylindrical spine, striated page block & gold cover rules
	var cover_m := _pbr_mat("book_cloth", cover_col)
	var board_m := _pbr_mat("book_cloth", cover_col.darkened(0.06))
	var page_m := _pbr_mat("paper_pages", Color(0.89, 0.85, 0.77))
	var gold_m := _pbr_mat("brushed_brass", ink_col)
	var holder := Node3D.new()
	holder.position = pos
	holder.rotation.y = rot_y
	parent.add_child(holder)
	var sr := thick * 0.5
	_prop_pbr_box(Vector3(size_xz.x - sr * 0.5, 0.004, size_xz.y), board_m, Vector3(sr * 0.25, 0.002, 0.0), holder, false, false)
	_prop_pbr_box(Vector3(size_xz.x - 0.012, thick - 0.008, size_xz.y - 0.010), page_m, Vector3(0.004, thick * 0.5, 0.0), holder, false, false)
	_prop_pbr_box(Vector3(size_xz.x - sr * 0.5, 0.004, size_xz.y), cover_m, Vector3(sr * 0.25, thick - 0.002, 0.0), holder, false, false)
	# Curved cylindrical bound spine along left edge
	_prop_cyl(sr, sr, size_xz.y, cover_m, Vector3(-size_xz.x * 0.5 + sr * 0.65, thick * 0.5, 0.0), holder, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	# Brushed-gold cover rule border + readable title/author
	_prop_pbr_box(Vector3(size_xz.x - 0.028, 0.001, 0.003), gold_m, Vector3(0.004, thick + 0.0008, -size_xz.y * 0.38), holder, false, false)
	_prop_pbr_box(Vector3(size_xz.x - 0.028, 0.001, 0.003), gold_m, Vector3(0.004, thick + 0.0008, size_xz.y * 0.38), holder, false, false)
	_book_title_label(title + "\n" + author, Vector3(0.006, thick + 0.0018, 0.0), Vector3(-PI * 0.5, 0.0, 0.0), ink_col.lightened(0.20), holder, 0.00085, 14)

func _fill_bookshelf_row_x(
	parent: Node3D,
	x_center: float,
	span_x: float,
	shelf_top_y: float,
	z_center: float,
	book_depth: float,
	seed_idx: int,
	classics: Array = []
) -> void:
	## Populate one horizontal shelf bay (running along X, spines facing +Z) with textured cloth books & classics
	var palette: Array[Color] = [
		Color(0.46, 0.24, 0.20),
		Color(0.24, 0.34, 0.44),
		Color(0.32, 0.42, 0.34),
		Color(0.56, 0.46, 0.30),
		Color(0.34, 0.33, 0.36),
		Color(0.62, 0.58, 0.50),
		Color(0.42, 0.30, 0.38),
	]
	var page_m := _pbr_mat("paper_pages", Color(0.88, 0.84, 0.76))
	var x_cur := x_center - span_x * 0.5 + 0.02
	var x_end := x_center + span_x * 0.5 - 0.02
	var idx := seed_idx
	var c_i := 0
	var placed := 0
	while x_cur < x_end - 0.045:
		if c_i < classics.size() and (placed == 2 or placed == 6 or x_cur > x_center - 0.06 * float(classics.size() - c_i)):
			var cd: Dictionary = classics[c_i]
			var cw: float = cd["w"]
			var ch: float = cd["h"]
			var cbd: float = book_depth * 0.90
			if x_cur + cw <= x_end:
				_add_classic_book_z(parent, x_cur + cw * 0.5, shelf_top_y, z_center - (book_depth - cbd) * 0.45, cw, ch, cbd, cd["col"], cd["band"], cd["title"])
				x_cur += cw + 0.004
				c_i += 1
				placed += 1
				continue
		if idx % 7 == 5 and x_cur < x_end - 0.14:
			x_cur += 0.068
			idx += 1
			continue
		var bw := 0.026 + float((idx * 13) % 5) * 0.007
		if x_cur + bw > x_end:
			break
		var bh := 0.175 + float((idx * 17) % 6) * 0.017
		var bd := book_depth * (0.76 + float((idx * 7) % 3) * 0.08)
		var col: Color = palette[(idx * 3 + seed_idx) % palette.size()]
		var bm := _pbr_mat("book_cloth", col)
		var z_off := (book_depth - bd) * 0.45
		var bx := x_cur + bw * 0.5
		var by := shelf_top_y + bh * 0.5
		var bz := z_center - z_off
		var sr := (bw - 0.003) * 0.5
		# Textured cloth cover + slightly rounded spine + striated cream top page-edge
		_prop_pbr_box(Vector3(bw - 0.003, bh, bd - sr * 0.5), bm, Vector3(bx, by, bz - sr * 0.25), parent, false, false)
		_prop_cyl(sr, sr, bh, bm, Vector3(bx, by, bz + bd * 0.5 - sr * 0.65), parent, Vector3.ZERO, false, 8)
		_prop_pbr_box(Vector3(bw - 0.009, 0.004, bd - 0.012), page_m, Vector3(bx, shelf_top_y + bh - 0.001, bz - 0.004), parent, false, false)
		x_cur += bw + 0.003
		idx += 1
		placed += 1

func _fill_bookshelf_row_z(
	parent: Node3D,
	x_center: float,
	book_depth: float,
	shelf_top_y: float,
	z_center: float,
	span_z: float,
	in_dir: float,
	seed_idx: int,
	classics: Array = []
) -> void:
	## Populate one shelf bay running along Z (spines facing in_dir along X) with textured cloth books
	var palette: Array[Color] = [
		Color(0.46, 0.24, 0.20),
		Color(0.24, 0.34, 0.44),
		Color(0.32, 0.42, 0.34),
		Color(0.56, 0.46, 0.30),
		Color(0.34, 0.33, 0.36),
		Color(0.62, 0.58, 0.50),
	]
	var page_m := _pbr_mat("paper_pages", Color(0.88, 0.84, 0.76))
	var z_cur := z_center - span_z * 0.5 + 0.015
	var z_end := z_center + span_z * 0.5 - 0.015
	var idx := seed_idx
	var c_i := 0
	var placed := 0
	while z_cur < z_end - 0.04:
		if c_i < classics.size() and (placed == 1 or placed == 4):
			var cd: Dictionary = classics[c_i]
			var cw: float = cd["w"]
			var ch: float = cd["h"]
			var cbd: float = book_depth * 0.88
			if z_cur + cw <= z_end:
				_add_classic_book_x(parent, x_center - in_dir * (book_depth - cbd) * 0.42, shelf_top_y, z_cur + cw * 0.5, cw, ch, cbd, in_dir, cd["col"], cd["band"], cd["title"])
				z_cur += cw + 0.004
				c_i += 1
				placed += 1
				continue
		if idx % 6 == 4 and z_cur < z_end - 0.10:
			z_cur += 0.048
			idx += 1
			continue
		var bw := 0.025 + float((idx * 11) % 4) * 0.007
		if z_cur + bw > z_end:
			break
		var bh := 0.17 + float((idx * 13) % 5) * 0.015
		var bd := book_depth * (0.78 + float((idx * 5) % 3) * 0.07)
		var col: Color = palette[(idx * 5 + seed_idx) % palette.size()]
		var bm := _pbr_mat("book_cloth", col)
		var x_off := -in_dir * (book_depth - bd) * 0.42
		var bx := x_center + x_off
		var by := shelf_top_y + bh * 0.5
		var bz := z_cur + bw * 0.5
		var sr := (bw - 0.003) * 0.5
		_prop_pbr_box(Vector3(bd - sr * 0.5, bh, bw - 0.003), bm, Vector3(bx - in_dir * (sr * 0.25), by, bz), parent, false, false)
		_prop_cyl(sr, sr, bh, bm, Vector3(bx + in_dir * (bd * 0.5 - sr * 0.65), by, bz), parent, Vector3.ZERO, false, 8)
		_prop_pbr_box(Vector3(bd - 0.012, 0.004, bw - 0.009), page_m, Vector3(bx - in_dir * 0.004, shelf_top_y + bh - 0.001, bz), parent, false, false)
		z_cur += bw + 0.003
		idx += 1
		placed += 1

func _build_berth_bookcase(
	parent: Node3D,
	x_center: float,
	width_x: float,
	depth_z: float,
	height_y: float,
	ftop: float,
	z_back: float,
	frame_m: Material,
	frame_dk_m: Material,
	wood_m: Material,
	steel_m: Material,
	seed_idx: int,
	is_outer: bool,
	populate_books: bool = true
) -> void:
	## Tall powder-coated steel & walnut-wood crew bookcase against the South wall (facing +Z)
	var zc := z_back + depth_z * 0.5
	var side_t := 0.032
	var shelf_t := 0.026
	var gold := Color(0.80, 0.68, 0.40)
	var silver := Color(0.78, 0.80, 0.83)
	var basket_m := _pbr_mat("woven_rug", Color(0.40, 0.38, 0.35))
	var basket_rim_m := _pbr_mat("leather", Color(0.46, 0.38, 0.31))
	# Solid back panel + side cheeks (stopped 3 mm below wood top cap to guarantee ZERO Z-fighting!) + recessed toe-kick base + grained walnut top crown
	var cap_t := 0.036
	var body_h := height_y - cap_t - 0.003
	_prop_pbr_box(Vector3(width_x - side_t * 2.0, body_h, 0.024), frame_dk_m, Vector3(x_center, ftop + body_h * 0.5, z_back + 0.012), parent, true, false)
	for sx: float in [-1.0, 1.0]:
		_prop_pbr_box(Vector3(side_t, body_h, depth_z), frame_m, Vector3(x_center + sx * (width_x * 0.5 - side_t * 0.5), ftop + body_h * 0.5, zc), parent, true, true)
	_prop_pbr_box(Vector3(width_x - side_t * 2.0, 0.075, depth_z - 0.055), frame_dk_m, Vector3(x_center, ftop + 0.038, zc - 0.018), parent, false, false)
	_prop_pbr_box(Vector3(width_x + 0.006, cap_t, depth_z + 0.014), wood_m, Vector3(x_center, ftop + height_y - cap_t * 0.5, zc + 0.007), parent, false, false)
	# 5 shelf tiers (bottom base + 4 interior wood shelves)
	var inner_w := width_x - side_t * 2.0 - 0.008
	var shelf_ys: Array[float] = [0.085, 0.43, 0.77, 1.12, 1.48]
	var classics_tier3: Array = (
		[
			{"title": "ROBINSON CRUSOE", "w": 0.044, "h": 0.245, "col": Color(0.54, 0.34, 0.20), "band": gold},
			{"title": "WAR OF THE WORLDS", "w": 0.040, "h": 0.238, "col": Color(0.50, 0.18, 0.16), "band": gold},
		] if is_outer else [
			{"title": "FRANKENSTEIN", "w": 0.040, "h": 0.240, "col": Color(0.18, 0.34, 0.24), "band": gold},
			{"title": "THE TIME MACHINE", "w": 0.036, "h": 0.228, "col": Color(0.32, 0.24, 0.19), "band": gold},
		]
	)
	var classics_tier4: Array = (
		[
			{"title": "A PRINCESS OF MARS", "w": 0.042, "h": 0.242, "col": Color(0.58, 0.28, 0.18), "band": gold},
			{"title": "20,000 LEAGUES", "w": 0.046, "h": 0.250, "col": Color(0.18, 0.28, 0.42), "band": silver},
		] if is_outer else [
			{"title": "TREASURE ISLAND", "w": 0.042, "h": 0.236, "col": Color(0.18, 0.36, 0.38), "band": gold},
			{"title": "DON QUIXOTE", "w": 0.052, "h": 0.258, "col": Color(0.46, 0.20, 0.22), "band": gold},
		]
	)
	var basket_mesh := _mesh_superellipsoid(Vector3(inner_w * 0.43, 0.24, depth_z - 0.07), 0.26, 0.26, false, 14, 8)
	var basket_rim_mesh := _mesh_superellipsoid(Vector3(inner_w * 0.44, 0.024, depth_z - 0.064), 0.32, 0.28, false, 14, 6)
	for si in range(shelf_ys.size()):
		var sy: float = shelf_ys[si]
		_prop_pbr_box(Vector3(inner_w, shelf_t, depth_z - 0.026), wood_m, Vector3(x_center, ftop + sy, zc + 0.012), parent, false, false)
		if not populate_books:
			continue
		var top_y := ftop + sy + shelf_t * 0.5
		if si == 0:
			# Bottom shelf: twin softly-rounded woven cloth stowage baskets with leather trim & cylindrical pull
			for bx: float in [-inner_w * 0.24, inner_w * 0.24]:
				_prop_mesh(basket_mesh, basket_m, Vector3(x_center + bx, top_y + 0.12, zc + 0.01), parent, Vector3.ZERO, false)
				_prop_mesh(basket_rim_mesh, basket_rim_m, Vector3(x_center + bx, top_y + 0.236, zc + 0.01), parent, Vector3.ZERO, false)
				_add_bar_handle(parent, Vector3(x_center + bx, top_y + 0.15, z_back + depth_z - 0.026), 0.10, "x", Vector3(0.0, 0.0, 1.0), steel_m, 0.0055)
		elif si == 2 and not is_outer:
			# Inner bookcase mid-shelf: vertical books + horizontal stacked classic volumes + steel bookend (no plants)
			_fill_bookshelf_row_x(parent, x_center - inner_w * 0.18, inner_w * 0.58, top_y, zc + 0.02, depth_z - 0.11, seed_idx + 11)
			_add_flat_classic_book(parent, Vector3(x_center + inner_w * 0.26, top_y, zc + 0.01), Vector2(0.16, 0.22), 0.030, 0.08, Color(0.24, 0.34, 0.44), gold, "DRACULA", "B. STOKER")
			_add_flat_classic_book(parent, Vector3(x_center + inner_w * 0.26, top_y + 0.030, zc + 0.01), Vector2(0.145, 0.20), 0.024, -0.06, Color(0.54, 0.42, 0.28), gold, "THE PRINCE", "MACHIAVELLI")
		elif si == 3:
			_fill_bookshelf_row_x(parent, x_center, inner_w - 0.02, top_y, zc + 0.02, depth_z - 0.11, seed_idx + si * 5, classics_tier3)
		elif si == 4:
			_fill_bookshelf_row_x(parent, x_center, inner_w - 0.02, top_y, zc + 0.02, depth_z - 0.11, seed_idx + si * 5, classics_tier4)
		else:
			_fill_bookshelf_row_x(parent, x_center, inner_w - 0.02, top_y, zc + 0.02, depth_z - 0.11, seed_idx + si * 5)

func _berth_kelvin_color(hab_name: String, berth_idx: int) -> Color:
	var p := _get_berth_profile(hab_name, berth_idx)
	return p["lamp_col"] as Color

func _add_berth_soft_ambient_fill(parent_light: Light3D, berth_center: Vector3, col: Color) -> void:
	## Softens harsh bedroom shadows when the berth light is ON via wider pendant penumbra +
	## 2 strictly-contained non-shadow ceiling-bounce fills (omni_range=1.42 m < 1.46 m wall gap ->
	## ZERO bleed into adjacent dark rooms or outside roofs, ZERO extra shadow-atlas slots!).
	if parent_light is OmniLight3D:
		var pl := parent_light as OmniLight3D
		pl.shadow_blur = 2.6
		pl.light_size = 0.25
		pl.omni_attenuation = 0.92
	for x_off: float in [-1.25, 1.25]:
		var fill := OmniLight3D.new()
		fill.name = "BerthSoftBounceFill_W" if x_off < 0.0 else "BerthSoftBounceFill_E"
		fill.shadow_enabled = false
		fill.omni_range = 1.42
		fill.omni_attenuation = 1.15
		fill.light_color = col
		fill.light_energy = 0.0
		fill.light_specular = 0.12
		fill.distance_fade_enabled = true
		fill.distance_fade_begin = 14.0
		fill.distance_fade_length = 3.0
		# Parented to target_light so LightSwitch visibility toggles it automatically in lockstep!
		fill.position = (berth_center + Vector3(x_off, 0.0, 0.0)) - parent_light.position
		parent_light.add_child(fill)
		_dimmable_fixtures.append({
			"light": fill,
			"base_energy": 0.48,
			"diffusers": [],
			"parent_gated": true,
			"hab": _cur_hab_tag,
		})

func _get_berth_profile(hab_name: String, berth_idx: int) -> Dictionary:
	## Returns per-crew bedding, throw, rug & Kelvin lighting profile (NPC_ROOMS_CUSTOMIZATION_PROPOSAL.md).
	var key := "%s_%d" % [hab_name, berth_idx]
	match key:
		"H1_1": # Nadya Koroleva (3000K charcoal / burnt-rust)
			return {"duvet": Color(0.24, 0.25, 0.28), "throw": Color(0.64, 0.29, 0.16), "rug_field": Color(0.32, 0.33, 0.36), "rug_stripe": Color(0.62, 0.30, 0.18), "lamp_col": Color(1.0, 0.90, 0.78)}
		"H1_2": # Cal MacLeod (3200K slate / Scottish tartan green-navy)
			return {"duvet": Color(0.30, 0.34, 0.40), "throw": Color(0.18, 0.36, 0.28), "rug_field": Color(0.28, 0.30, 0.33), "rug_stripe": Color(0.22, 0.40, 0.32), "lamp_col": Color(1.0, 0.91, 0.80)}
		"H1_3": # Mateo Delgado (2700K warm denim / terracotta desert)
			return {"duvet": Color(0.22, 0.32, 0.46), "throw": Color(0.72, 0.38, 0.24), "rug_field": Color(0.50, 0.40, 0.32), "rug_stripe": Color(0.74, 0.42, 0.26), "lamp_col": Color(1.0, 0.86, 0.70)}
		"H1_4": # Dr. Samira Al-Mansoor (4500K crisp clinical white / deep navy)
			return {"duvet": Color(0.90, 0.91, 0.90), "throw": Color(0.16, 0.24, 0.38), "rug_field": Color(0.46, 0.48, 0.52), "rug_stripe": Color(0.20, 0.28, 0.42), "lamp_col": Color(0.97, 0.98, 1.0)}
		"H2_PLAYER_1": # Dr. Tessa Lindholm (4200K Nordic oatmeal / pale sage)
			return {"duvet": Color(0.78, 0.74, 0.66), "throw": Color(0.56, 0.66, 0.56), "rug_field": Color(0.64, 0.58, 0.48), "rug_stripe": Color(0.50, 0.60, 0.50), "lamp_col": Color(0.98, 0.97, 0.94)}
		"H2_PLAYER_2": # Dr. Keiko Takahashi (2800K indigo sashiko / moss green)
			return {"duvet": Color(0.19, 0.26, 0.40), "throw": Color(0.32, 0.46, 0.30), "rug_field": Color(0.66, 0.62, 0.48), "rug_stripe": Color(0.24, 0.34, 0.46), "lamp_col": Color(1.0, 0.88, 0.74)}
		"H2_PLAYER_3": # Dr. Kwame Mensah (3100K espresso / ochre-gold)
			return {"duvet": Color(0.30, 0.23, 0.19), "throw": Color(0.74, 0.54, 0.20), "rug_field": Color(0.42, 0.28, 0.22), "rug_stripe": Color(0.76, 0.56, 0.22), "lamp_col": Color(1.0, 0.90, 0.78)}
		"H3_1": # Dr. Elena Reyes (3000K dusty rose-clay / cream waffle)
			return {"duvet": Color(0.64, 0.42, 0.38), "throw": Color(0.86, 0.82, 0.74), "rug_field": Color(0.62, 0.56, 0.50), "rug_stripe": Color(0.66, 0.44, 0.40), "lamp_col": Color(1.0, 0.90, 0.78)}
		"H3_2": # Dr. Lukas Weber (4600K charcoal / ice-blue)
			return {"duvet": Color(0.24, 0.26, 0.29), "throw": Color(0.44, 0.66, 0.80), "rug_field": Color(0.32, 0.35, 0.39), "rug_stripe": Color(0.46, 0.68, 0.82), "lamp_col": Color(0.95, 0.97, 1.0)}
		"H3_3": # Lin Mei-Hua (3200K twilight-cobalt / burnt amber)
			return {"duvet": Color(0.20, 0.28, 0.48), "throw": Color(0.78, 0.42, 0.18), "rug_field": Color(0.28, 0.30, 0.34), "rug_stripe": Color(0.80, 0.44, 0.20), "lamp_col": Color(1.0, 0.91, 0.80)}
		"H3_4": # Owen "Ollie" Halvorsen (2700K dim hacker-amber / olive)
			return {"duvet": Color(0.34, 0.38, 0.28), "throw": Color(0.52, 0.54, 0.56), "rug_field": Color(0.28, 0.29, 0.26), "rug_stripe": Color(0.74, 0.48, 0.16), "lamp_col": Color(1.0, 0.85, 0.68)}
		_: # H2_PLAYER_4 — THE PLAYER (3500K clean baseline)
			return {"duvet": Color(0.33, 0.42, 0.50), "throw": Color(0.62, 0.37, 0.28), "rug_field": Color(0.44, 0.40, 0.36), "rug_stripe": Color(0.58, 0.38, 0.29), "lamp_col": Color(1.0, 0.93, 0.84)}

func _make_calligraphy_mat() -> StandardMaterial3D:
	## Procedural high-contrast Japanese shodo ink-brush hanging scroll ("共生" / "生") for Dr. Keiko's berth!
	var key := "keiko_shodo_scroll"
	if _emissive_mats.has(key):
		return _emissive_mats[key]
	var w := 192
	var h := 320
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.93, 0.90, 0.82))
	# Subtle washi paper fibers & indigo silk border
	for y in range(h):
		for x in range(w):
			if x < 14 or x >= w - 14 or y < 20 or y >= h - 20:
				img.set_pixel(x, y, Color(0.18, 0.24, 0.36))
			elif x < 18 or x >= w - 18 or y < 24 or y >= h - 24:
				img.set_pixel(x, y, Color(0.76, 0.66, 0.44))
	var ink := Color(0.10, 0.10, 0.12)
	# Brush-stroke helper via soft circular dabs (bold Kanji "生" — Life / Growth + "土" — Earth/Soil!)
	var draw_stroke := func(p0: Vector2, p1: Vector2, r0: float, r1: float) -> void:
		var steps := 28
		for si in range(steps + 1):
			var t := float(si) / float(steps)
			var pt := p0.lerp(p1, t)
			var rad := lerpf(r0, r1, t)
			var ir := int(ceil(rad))
			for dy in range(-ir, ir + 1):
				for dx in range(-ir, ir + 1):
					if float(dx * dx + dy * dy) <= rad * rad:
						var px := int(pt.x) + dx
						var py := int(pt.y) + dy
						if px >= 18 and px < w - 18 and py >= 24 and py < h - 24:
							img.set_pixel(px, py, ink)
	# Top character: "生" (Life)
	draw_stroke.call(Vector2(66, 56), Vector2(46, 104), 7.5, 4.5) # left sweep
	draw_stroke.call(Vector2(56, 86), Vector2(142, 82), 6.5, 8.0) # upper horizontal
	draw_stroke.call(Vector2(96, 46), Vector2(96, 152), 8.5, 7.5) # center vertical
	draw_stroke.call(Vector2(62, 118), Vector2(134, 114), 6.0, 7.0) # mid horizontal
	draw_stroke.call(Vector2(42, 152), Vector2(152, 148), 7.5, 8.5) # bottom horizontal
	# Lower character: "土" (Earth / Soil)
	draw_stroke.call(Vector2(58, 212), Vector2(136, 208), 7.0, 7.5)
	draw_stroke.call(Vector2(96, 178), Vector2(96, 258), 8.5, 8.0)
	draw_stroke.call(Vector2(44, 258), Vector2(150, 254), 8.0, 8.5)
	# Traditional vermilion artist hanko seal stamp (bottom-left)
	img.fill_rect(Rect2i(34, 268, 22, 22), Color(0.74, 0.16, 0.14))
	img.fill_rect(Rect2i(38, 272, 14, 14), Color(0.93, 0.90, 0.82))
	img.fill_rect(Rect2i(41, 275, 8, 8), Color(0.74, 0.16, 0.14))
	img.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.82
	_emissive_mats[key] = mat
	return mat

func _make_wall_art_mat(key: String, kind: String) -> StandardMaterial3D:
	## Procedural framed wall prints (SHARAD radar, blue Mars sunset, HiRISE map, Swedish birch, retro posters).
	if _emissive_mats.has(key):
		return _emissive_mats[key]
	var w := 192
	var h := 128
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	match kind:
		"sharad":
			img.fill(Color(0.05, 0.08, 0.14))
			for x in range(w):
				var surf_y := int(34.0 + 5.0 * sin(float(x) * 0.06))
				var ice_bot := int(86.0 + 10.0 * sin(float(x) * 0.035 + 1.1))
				for y in range(surf_y, mini(h - 6, ice_bot)):
					var t := float(y - surf_y) / maxf(1.0, float(ice_bot - surf_y))
					img.set_pixel(x, y, Color(0.14, 0.56, 0.88).lerp(Color(0.08, 0.22, 0.44), t))
				img.fill_rect(Rect2i(x, surf_y - 2, 1, 3), Color(0.88, 0.56, 0.30))
		"mars_sunset":
			for y in range(h):
				var t := float(y) / float(h)
				var col := Color(0.12, 0.18, 0.34).lerp(Color(0.46, 0.62, 0.82), clampf(t * 1.4, 0.0, 1.0))
				if y > int(h * 0.68):
					col = Color(0.16, 0.10, 0.09)
				for x in range(w):
					img.set_pixel(x, y, col)
			# Pale blue Martian sun halo at horizon
			var sc := Vector2(w * 0.52, h * 0.62)
			for y in range(h):
				for x in range(w):
					var d := Vector2(x, y).distance_to(sc)
					if d < 28.0 and y <= int(h * 0.68):
						var g := 1.0 - d / 28.0
						img.set_pixel(x, y, img.get_pixel(x, y).lerp(Color(0.86, 0.94, 1.0), g * g))
		"hirise":
			for y in range(h):
				for x in range(w):
					var v := 0.5 + 0.35 * sin(float(x) * 0.07) * cos(float(y) * 0.09) + 0.15 * sin(float(x + y) * 0.14)
					var c := Color(0.46, 0.26, 0.18).lerp(Color(0.76, 0.52, 0.34), clampf(v, 0.0, 1.0))
					if absf(fmod(v * 8.0, 1.0)) < 0.08:
						c = c.darkened(0.35)
					img.set_pixel(x, y, c)
			for pt: Vector2i in [Vector2i(52, 44), Vector2i(118, 72), Vector2i(148, 36)]:
				img.fill_rect(Rect2i(pt.x - 3, pt.y - 3, 6, 6), Color(0.92, 0.22, 0.18))
		"birch":
			for y in range(h):
				var t := float(y) / float(h)
				var sky := Color(0.78, 0.84, 0.88).lerp(Color(0.88, 0.72, 0.36), clampf(t, 0.0, 1.0))
				for x in range(w):
					img.set_pixel(x, y, sky)
			for tx: int in [34, 72, 118, 156]:
				img.fill_rect(Rect2i(tx, 10, 10, h - 18), Color(0.94, 0.93, 0.90))
				for by in range(18, h - 18, 16):
					img.fill_rect(Rect2i(tx + 1, by, 7, 3), Color(0.24, 0.24, 0.22))
		"polaroids":
			img.fill(Color(0.24, 0.22, 0.20))
			var cols := [Color(0.26, 0.54, 0.36), Color(0.74, 0.44, 0.26), Color(0.32, 0.48, 0.68), Color(0.66, 0.48, 0.34)]
			for pi in range(6):
				var px := 12 + (pi % 3) * 60
				var py := 10 + (pi / 3) * 58
				img.fill_rect(Rect2i(px, py, 48, 50), Color(0.94, 0.93, 0.90))
				img.fill_rect(Rect2i(px + 4, py + 4, 40, 34), cols[pi % cols.size()])
		_: # retro sci-fi / Siberian bridge
			img.fill(Color(0.12, 0.15, 0.22))
			img.fill_rect(Rect2i(0, 84, w, 44), Color(0.68, 0.34, 0.18))
			var sc2 := Vector2(w * 0.5, 52.0)
			for y in range(h):
				for x in range(w):
					if Vector2(x, y).distance_to(sc2) < 26.0:
						img.set_pixel(x, y, Color(0.92, 0.72, 0.30))
	img.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.65
	_emissive_mats[key] = mat
	return mat

func _add_framed_art(parent: Node3D, pos: Vector3, yaw: float, sz: Vector2, mat: Material) -> void:
	var frame_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.23))
	var root := Node3D.new()
	root.position = pos
	root.rotation.y = yaw
	parent.add_child(root)
	_prop_pbr_box(Vector3(sz.x + 0.04, sz.y + 0.04, 0.022), frame_m, Vector3.ZERO, root, false, false)
	var mi := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = sz
	mi.mesh = qm
	mi.material_override = mat
	mi.position = Vector3(0.0, 0.0, 0.013)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mi)

func _add_berth_personal_props(
	berth_root: Node3D,
	hab_name: String,
	berth_idx: int,
	out_x: float,
	in_dir: float,
	in_z0: float,
	in_z1: float,
	ftop: float,
	desk_cx: float,
	desk_top_y: float
) -> void:
	## Places each crewmember's bespoke wall art, cultural accents & personal mementos (0 extra shadow omnis!).
	var steel_m := _pbr_mat("brushed_steel", Color(0.76, 0.78, 0.82))
	var brass_m := _pbr_mat("brushed_brass", Color(0.84, 0.68, 0.34))
	var wood_m := _pbr_mat("wood", Color(0.64, 0.44, 0.26))
	var dark_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.24))
	var red_m := _pbr_mat("powdercoat", Color(0.74, 0.20, 0.18))
	var green_m := _pbr_mat("powdercoat", Color(0.22, 0.56, 0.34))
	var blue_m := _pbr_mat("powdercoat", Color(0.22, 0.44, 0.68))
	var glass_m := StandardMaterial3D.new()
	glass_m.albedo_color = Color(0.74, 0.90, 0.92, 0.34)
	glass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_m.roughness = 0.06

	var wall_s_z := in_z0 + 0.022 # South wall above desk facing +Z (yaw = 0)
	var wall_n_z := in_z1 - 0.022 # North wall facing -Z (yaw = PI)
	var key := "%s_%d" % [hab_name, berth_idx]

	match key:
		"H1_1": # NADYA KOROLEVA — Cyrillic wall placards, Siberian bridge photo, calipers, brass plumb-bob & lease binders!
			HabUtilitiesBuilder._add_board_label(berth_root, Vector3(desk_cx - in_dir * 0.10, ftop + 1.50, wall_s_z), 0.0, Vector2(0.96, 0.50),
				Color(0.92, 0.90, 0.84), Color(0.18, 0.14, 0.14),
				"АРКАДИЯ-1 · СТРОЙПЛОЩАДКА\nДОПУСК ±0.5 мм · ГОСТ\nБЛОК 2 (H4–H6) · ГРАФИК")
			_add_framed_art(berth_root, Vector3(out_x + in_dir * 2.85, ftop + 1.54, wall_n_z), PI, Vector2(0.56, 0.38), _make_wall_art_mat("nadya_bridge", "retro"))
			# Brass plumb-bob on lander-aluminum tray + vernier calipers on desk + Meridian lease binders
			_prop_pbr_box(Vector3(0.22, 0.014, 0.16), steel_m, Vector3(desk_cx - in_dir * 0.44, desk_top_y + 0.007, in_z0 + 0.44), berth_root, false, false)
			_prop_cyl(0.004, 0.024, 0.065, brass_m, Vector3(desk_cx - in_dir * 0.44, desk_top_y + 0.044, in_z0 + 0.44), berth_root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
			_prop_pbr_box(Vector3(0.26, 0.008, 0.042), steel_m, Vector3(desk_cx + in_dir * 0.46, desk_top_y + 0.006, in_z0 + 0.48), berth_root, false, false, Vector3(0.0, 0.22, 0.0))
		"H1_2": # CAL MACLEOD — North Sea rig photo, FSP binders, steel thermos, basalt cobble paperweight
			_add_framed_art(berth_root, Vector3(desk_cx, ftop + 1.52, wall_s_z), 0.0, Vector2(0.72, 0.46), _make_wall_art_mat("cal_rig", "mars_sunset"))
			HabUtilitiesBuilder._add_board_label(berth_root, Vector3(out_x + in_dir * 3.10, ftop + 1.52, wall_n_z), PI, Vector2(0.74, 0.40),
				Color(0.94, 0.88, 0.72), Color(0.16, 0.18, 0.22),
				"500V DC LOTO CARD\nPASCHEN-SAFE SEALED\nFSP-1/2/3 MICROGRID")
			# Insulated stainless thermos (hero GLB, clear of desk mug at +0.55!) + dark basalt cobble paperweight
			if _mount_drinkware_glb(berth_root, DRINK_GLB_TRAVEL_THERMOS, Vector3(desk_cx + in_dir * 0.36, desk_top_y, in_z0 + 0.24), 0.4) == null:
				_prop_cyl(0.042, 0.044, 0.24, steel_m, Vector3(desk_cx + in_dir * 0.36, desk_top_y + 0.12, in_z0 + 0.24), berth_root, Vector3.ZERO, false, 14)
			_prop_mesh(_mesh_superellipsoid(Vector3(0.085, 0.052, 0.068), 0.65, 0.55, true, 12, 8), dark_m, Vector3(desk_cx - in_dir * 0.44, desk_top_y + 0.026, in_z0 + 0.42), berth_root, Vector3.ZERO, false)
		"H1_3": # MATEO DELGADO — Corpus Christi postcard, Sabatier chart, AND detachable H1_Mateo_GuitarWallMount!
			_add_framed_art(berth_root, Vector3(desk_cx - in_dir * 0.28, ftop + 1.52, wall_s_z), 0.0, Vector2(0.46, 0.34), _make_wall_art_mat("mateo_bay", "birch"))
			HabUtilitiesBuilder._add_board_label(berth_root, Vector3(desk_cx + in_dir * 0.28, ftop + 1.52, wall_s_z), 0.0, Vector2(0.56, 0.36),
				Color(0.94, 0.92, 0.86), Color(0.16, 0.24, 0.34),
				"SABATIER ISRU\nCO2 + 4H2 -> CH4 + 2H2O\nCORPUS CHRISTI, TX")
			# Wall-mounted travel acoustic guitar on North wall (group "mateo_guitar_cradle" — hides when Mateo carries it!)
			var g_cradle := Node3D.new()
			g_cradle.name = "H1_Mateo_GuitarWallMount"
			g_cradle.add_to_group("mateo_guitar_cradle")
			g_cradle.position = Vector3(out_x + in_dir * 3.15, ftop + 1.38, wall_n_z - 0.08)
			g_cradle.rotation.y = PI
			berth_root.add_child(g_cradle)
			var g_body := _mesh_superellipsoid(Vector3(0.34, 0.44, 0.095), 0.58, 0.42, false, 14, 10)
			_prop_mesh(g_body, wood_m, Vector3(0.0, -0.18, 0.0), g_cradle, Vector3.ZERO, false)
			_prop_pbr_box(Vector3(0.052, 0.48, 0.026), dark_m, Vector3(0.0, 0.24, -0.01), g_cradle, false, false)
			_prop_cyl(0.048, 0.048, 0.012, dark_m, Vector3(0.0, -0.12, 0.048), g_cradle, Vector3(PI * 0.5, 0.0, 0.0), false, 14)
			_mark_subtree_no_batch(g_cradle)
		"H1_4": # DR. SAMIRA AL-MANSOOR — McMurdo patch, radiation schedule, coiled stethoscope on PEEK hook
			HabUtilitiesBuilder._add_board_label(berth_root, Vector3(desk_cx, ftop + 1.52, wall_s_z), 0.0, Vector2(0.84, 0.46),
				Color(0.95, 0.96, 0.97), Color(0.14, 0.22, 0.34),
				"MCMURDO WINTER-OVER · ER\nARCADIA 0.38g COUNTERMEASURE\nRADIATION DOSE LOG: NOMINAL")
			# Coiled stethoscope hanging cleanly on North wall PEEK hook + hydration sports bottle on desk
			var st_pos := Vector3(out_x + in_dir * 3.10, ftop + 1.48, wall_n_z - 0.04)
			_prop_mesh(HabUtilitiesBuilder._torus_mesh(0.09, 0.012), dark_m, st_pos, berth_root, Vector3(PI * 0.5, 0.0, 0.0), false)
			_prop_cyl(0.026, 0.026, 0.016, steel_m, st_pos + Vector3(0.0, -0.11, 0.0), berth_root, Vector3(PI * 0.5, 0.0, 0.0), false, 12)
			_mount_drinkware_glb(berth_root, DRINK_GLB_SPORTS_BOTTLE, Vector3(desk_cx - in_dir * 0.48, desk_top_y, in_z0 + 0.42), -0.45, true)
		"H2_PLAYER_1": # DR. TESSA LINDHOLM — Swedish birch print, copper gooseneck pour-over kettle & "SOL 1 MOTHER" jar!
			_add_framed_art(berth_root, Vector3(desk_cx, ftop + 1.52, wall_s_z), 0.0, Vector2(0.76, 0.48), _make_wall_art_mat("tessa_birch", "birch"))
			# Copper gooseneck pour-over kettle + ceramic V60 dripper + "SOL 1 MOTHER" glass sourdough jar
			var kx := desk_cx + in_dir * 0.48
			_prop_cyl(0.052, 0.068, 0.14, brass_m, Vector3(kx, desk_top_y + 0.07, in_z0 + 0.24), berth_root, Vector3.ZERO, false, 16)
			_prop_cyl(0.008, 0.008, 0.12, brass_m, Vector3(kx - in_dir * 0.075, desk_top_y + 0.09, in_z0 + 0.24), berth_root, Vector3(0.0, 0.0, in_dir * 0.52), false, 8)
			var jar_mi := _prop_cyl(0.042, 0.042, 0.11, glass_m, Vector3(desk_cx - in_dir * 0.46, desk_top_y + 0.055, in_z0 + 0.42), berth_root, Vector3.ZERO, false, 14)
			jar_mi.set_meta("no_batch", true)
			_prop_cyl(0.036, 0.036, 0.05, _pbr_mat("ceramic", Color(0.86, 0.80, 0.66)), Vector3(desk_cx - in_dir * 0.46, desk_top_y + 0.028, in_z0 + 0.42), berth_root, Vector3.ZERO, false, 12)
		"H2_PLAYER_2": # DR. KEIKO TAKAHASHI — Framed Japanese shodo calligraphy scroll ("生土") & glowing Bryum moss terrarium!
			_add_framed_art(berth_root, Vector3(desk_cx, ftop + 1.54, wall_s_z), 0.0, Vector2(0.46, 0.74), _make_calligraphy_mat())
			# Sealed borosilicate Bryum moss micro-terrarium flask with 1W mini-LED glow!
			var tx := desk_cx + in_dir * 0.48
			var tz := in_z0 + 0.26
			var t_gls := _prop_cyl(0.068, 0.088, 0.20, glass_m, Vector3(tx, desk_top_y + 0.10, tz), berth_root, Vector3.ZERO, false, 16)
			t_gls.set_meta("no_batch", true)
			_prop_cyl(0.076, 0.082, 0.04, dark_m, Vector3(tx, desk_top_y + 0.02, tz), berth_root, Vector3.ZERO, false, 14)
			_prop_mesh(_mesh_superellipsoid(Vector3(0.11, 0.05, 0.11), 0.70, 0.70, true, 12, 8), green_m, Vector3(tx, desk_top_y + 0.055, tz), berth_root, Vector3.ZERO, false)
			_emissive_box(Vector3(0.05, 0.010, 0.05), Color(0.86, 0.96, 0.82), Color(0.90, 1.0, 0.86), 1.35, Vector3(tx, desk_top_y + 0.195, tz), berth_root)
		"H2_PLAYER_3": # DR. KWAME MENSAH — HiRISE Arcadia outcrop map, mid-game magnetic travel chess set & basalt cobbles!
			_add_framed_art(berth_root, Vector3(desk_cx, ftop + 1.52, wall_s_z), 0.0, Vector2(0.84, 0.50), _make_wall_art_mat("kwame_hirise", "hirise"))
			# Mid-game magnetic wooden travel chess set on desk corner
			var ch_x := desk_cx - in_dir * 0.46
			var ch_z := in_z0 + 0.40
			_prop_pbr_box(Vector3(0.24, 0.018, 0.24), wood_m, Vector3(ch_x, desk_top_y + 0.009, ch_z), berth_root, false, false)
			for ci in range(6):
				_prop_cyl(0.008, 0.011, 0.036, _pbr_mat("ceramic", Color(0.92, 0.88, 0.78)) if ci % 2 == 0 else dark_m, Vector3(ch_x - 0.07 + float(ci) * 0.028, desk_top_y + 0.036, ch_z + (0.04 if ci % 2 == 0 else -0.04)), berth_root, Vector3.ZERO, false, 8)
		"H3_1": # DR. ELENA REYES — Crew candid polaroid collage & stacked compact Euro board games!
			_add_framed_art(berth_root, Vector3(desk_cx, ftop + 1.52, wall_s_z), 0.0, Vector2(0.82, 0.50), _make_wall_art_mat("elena_polaroids", "polaroids"))
			for gi in range(3):
				var gcol := red_m if gi == 0 else (blue_m if gi == 1 else green_m)
				_prop_pbr_box(Vector3(0.26, 0.046, 0.20), gcol, Vector3(desk_cx - in_dir * 0.48, desk_top_y + 0.023 + float(gi) * 0.048, in_z0 + 0.42), berth_root, false, false, Vector3(0.0, float(gi) * 0.08, 0.0))
		"H3_2": # DR. LUKAS WEBER — Panoramic SHARAD glowing blue glacier radar cross-section print & alpine carabiner!
			_add_framed_art(berth_root, Vector3(desk_cx, ftop + 1.52, wall_s_z), 0.0, Vector2(0.98, 0.46), _make_wall_art_mat("lukas_sharad", "sharad"))
			_prop_mesh(HabUtilitiesBuilder._torus_mesh(0.038, 0.008), blue_m, Vector3(desk_cx + in_dir * 0.48, desk_top_y + 0.012, in_z0 + 0.46), berth_root, Vector3.ZERO, false)
		"H3_3": # LIN MEI-HUA — 4 blue Mars-sunset astrophotography prints, 300mm telephoto astro-lens & 3 glass marbles!
			for pi in range(4):
				var px := desk_cx - 0.24 + float(pi % 2) * 0.48
				var py := ftop + 1.36 + float(pi / 2) * 0.34
				_add_framed_art(berth_root, Vector3(px, py, wall_s_z), 0.0, Vector2(0.40, 0.26), _make_wall_art_mat("mei_sunset", "mars_sunset"))
			# Mirrorless camera + 300mm telephoto astro-lens on PEEK cradle + 3 basalt-glass marbles
			_prop_pbr_box(Vector3(0.12, 0.085, 0.065), dark_m, Vector3(desk_cx - in_dir * 0.50, desk_top_y + 0.055, in_z0 + 0.38), berth_root, false, false)
			_prop_cyl(0.038, 0.034, 0.22, dark_m, Vector3(desk_cx - in_dir * 0.36, desk_top_y + 0.055, in_z0 + 0.38), berth_root, Vector3(0.0, 0.0, PI * 0.5), false, 14)
			for mi in range(3):
				_prop_mesh(HabUtilitiesBuilder._sphere_mesh(0.014, 10, 8), blue_m if mi != 1 else brass_m, Vector3(desk_cx + in_dir * (0.42 + float(mi) * 0.042), desk_top_y + 0.014, in_z0 + 0.44), berth_root, Vector3.ZERO, false)
		"H3_4": # OWEN "OLLIE" HALVORSEN — 75% mech keyboard, blinking 8 TB NVMe media server, retro sci-fi Tyvek posters!
			for pi in range(2):
				_add_framed_art(berth_root, Vector3(desk_cx - 0.26 + float(pi) * 0.52, ftop + 1.52, wall_s_z), 0.0, Vector2(0.42, 0.54), _make_wall_art_mat("ollie_scifi", "retro"))
			# Brushed-aluminum 8 TB NVMe Outpost Media Server box with blinking soft green LEDs
			var sx := desk_cx + in_dir * 0.50
			_prop_pbr_box(Vector3(0.18, 0.12, 0.24), steel_m, Vector3(sx, desk_top_y + 0.06, in_z0 + 0.22), berth_root, false, false)
			for li in range(3):
				_emissive_box(Vector3(0.014, 0.012, 0.008), Color(0.12, 0.42, 0.20), Color(0.22, 0.94, 0.44), 1.4, Vector3(sx - 0.04 + float(li) * 0.04, desk_top_y + 0.08, in_z0 + 0.344), berth_root)
		_: # H2_PLAYER_4 — THE PLAYER (Dr. Harlan Reeves' laminated pH reference card & TIST mug)
			HabUtilitiesBuilder._add_board_label(berth_root, Vector3(desk_cx, ftop + 1.50, wall_s_z), 0.0, Vector2(0.72, 0.42),
				Color(0.95, 0.94, 0.88), Color(0.16, 0.28, 0.22),
				"DR. HARLAN REEVES · TIST\npH TARGET: 5.8 - 6.2 (NFT)\nEC: 1.4-2.2 mS/cm · STAY CURIOUS")

const BERTH_MOD_PATHS := {
	"H1_1": "res://scripts/site/berths/berth_h1_b1_nadya.gd",
	"H1_2": "res://scripts/site/berths/berth_h1_b2_cal.gd",
	"H1_3": "res://scripts/site/berths/berth_h1_b3_mateo.gd",
	"H1_4": "res://scripts/site/berths/berth_h1_b4_samira.gd",
	"H2_PLAYER_1": "res://scripts/site/berths/berth_h2_b1_tessa.gd",
	"H2_PLAYER_2": "res://scripts/site/berths/berth_h2_b2_keiko.gd",
	"H2_PLAYER_3": "res://scripts/site/berths/berth_h2_b3_kwame.gd",
	"H2_PLAYER_4": "res://scripts/site/berths/berth_h2_b4_player.gd",
	"H3_1": "res://scripts/site/berths/berth_h3_b1_elena.gd",
	"H3_2": "res://scripts/site/berths/berth_h3_b2_lukas.gd",
	"H3_3": "res://scripts/site/berths/berth_h3_b3_mei.gd",
	"H3_4": "res://scripts/site/berths/berth_h3_b4_ollie.gd",
}

func _get_berth_mod_script_path(hab_name: String, berth_idx: int) -> String:
	return str(BERTH_MOD_PATHS.get("%s_%d" % [hab_name, berth_idx], ""))

const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")

func _load_berth_glb(res_path: String) -> Node3D:
	## Runtime GLB loader for custom berth hero props (res://assets/props/berths/...glb).
	## Uses shared GlbAssetCache at full 2048px cap (preserving crisp 2K pinboard/SOP typography)
	## with hardware S3TC/RGTC compression + mipmaps and zero duplicate GPU texture copies.
	var scene_root: Node3D = GlbAssetCacheScript.instantiate_glb(res_path, GlbAssetCacheScript.DEFAULT_MAX_TEXTURE_DIM)
	if scene_root == null:
		return null
	_mark_subtree_no_batch(scene_root)
	var st: Array[Node] = [scene_root]
	while not st.is_empty():
		var cur: Node = st.pop_back()
		if cur is MeshInstance3D:
			(cur as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		for ch in cur.get_children():
			st.append(ch)
	return scene_root

func _add_berth(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	door_on_plus_x: bool,
	door_z: float,
	title: String,
	y0: float,
	h: float,
	hab_name: String = "H2_PLAYER",
	berth_idx: int = 4,
	empty_block2: bool = false
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, Color(0.52, 0.46, 0.40), 4)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var part_x0 := absf(x0 - H2_X0) > 0.05
	var part_x1 := absf(x1 - H2_X1) > 0.05
	var door_x := x1 if door_on_plus_x else x0
	var berth_door := _add_prefab_door(parent, Vector2(door_x, door_z), y0 + FLOOR_T * 0.5, 1.0, 2.10, "SLIDE", "x", -1.0)
	_cur_hab_doors[title.to_lower().replace(" ", "")] = berth_door
	_fillet_room_corners(x0, x1, z0, z1, y0, h + ROOF_WALL_EXTRA_H, part_x0, part_x1, part_z0, true)

	# Clear interior coordinate frame (equalized 6.25 m E-W x 2.475 m N-S in all 4 berths):
	#   d  = distance inward from far outer wall (SHELL_W in B1/B2, SHELL_E in B3/B4)
	#   dz = distance north from inner South wall (in_z0 -> in_z1 = 2.475 m)
	var ftop := y0 + FLOOR_T * 0.5
	var out_x := x0 if door_on_plus_x else x1
	var in_dir := 1.0 if door_on_plus_x else -1.0
	var in_z0 := z0 + (WALL_T * 0.5 if part_z0 else 0.0)
	var in_z1 := z1 - WALL_T * 0.5

	# Room-scoped prop container (for Block 2 empty habs, parent directly into FurnitureStages["berthN"]!)
	var berth_root := Node3D.new()
	berth_root.name = title.replace(" ", "_") + "_Props"
	var berth_parent := parent
	if empty_block2:
		var bkey := "berth%d" % berth_idx
		if _cur_furn_groups.has(bkey):
			berth_parent = _cur_furn_groups[bkey] as Node3D
	berth_parent.add_child(berth_root)

	# Per-crew textile, rug & Kelvin lighting profile (strictly neutral factory issue for empty Block 2 habs!)
	var prof := _get_berth_profile(hab_name, berth_idx) if not empty_block2 else {
		"duvet": Color(0.54, 0.56, 0.58),
		"throw": Color(0.45, 0.47, 0.50),
		"rug_field": Color(0.40, 0.41, 0.43),
		"rug_stripe": Color(0.52, 0.53, 0.55),
		"lamp_col": Color(1.0, 0.93, 0.84),
	}
	var frame_m := _pbr_mat("powdercoat", Color(0.26, 0.28, 0.32))
	var frame_lt_m := _pbr_mat("powdercoat", Color(0.32, 0.35, 0.39))
	var frame_dk_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.23))
	var wood_m := _pbr_mat("wood", Color(0.62, 0.50, 0.39))
	var wood_dk_m := _pbr_mat("wood", Color(0.54, 0.43, 0.33))
	var steel_m := _pbr_mat("brushed_steel", Color(0.78, 0.80, 0.83))
	var brass_m := _pbr_mat("brushed_brass", Color(0.84, 0.70, 0.42))
	var leather_m := _pbr_mat("leather", Color(0.22, 0.23, 0.25))
	var rug_border_m := _pbr_mat("woven_rug", (prof["rug_field"] as Color).darkened(0.25))
	var rug_field_m := _pbr_mat("woven_rug", prof["rug_field"] as Color)
	var rug_stripe_m := _pbr_mat("woven_rug", prof["rug_stripe"] as Color)
	var gold_c := Color(0.80, 0.68, 0.40)
	var lamp_warm: Color = prof["lamp_col"] as Color

	# --- 1. HERO PLATFORM BED & 4-STATE INTERACTIVE BEDDING (shared GlbAssetCache GLB!) ---
	var bed_cx := out_x + in_dir * 0.66
	var bed_cz := in_z0 + 1.04
	var bed_ctrl := HabBedControllerScript.new()
	bed_ctrl.name = "HeroPlatformBed"
	bed_ctrl.position = Vector3(bed_cx, ftop, bed_cz)
	berth_root.add_child(bed_ctrl)
	var bed_key := "%s:berth%d" % [hab_name, berth_idx]
	var allow_bed_interact := (hab_name == "H2_PLAYER" and berth_idx == 4 and not empty_block2)
	bed_ctrl.setup_bed(bed_key, in_dir, prof["duvet"] as Color, prof["throw"] as Color, allow_bed_interact)

	# --- 2. SLEEK BEDSIDE NIGHTSTAND ONLY (Director trim: removed bulky corner bookshelf!) ---
	var corner_z0 := in_z0 + 2.04
	var corner_z1 := in_z1 - 0.045
	var corner_dz := corner_z1 - corner_z0
	var corner_zc := (corner_z0 + corner_z1) * 0.5
	var ns_w := 0.74
	var ns_h := 0.62
	var ns_cx := out_x + in_dir * (0.48 + ns_w * 0.5)
	_prop_pbr_box(Vector3(ns_w - 0.04, 0.05, corner_dz - 0.06), frame_dk_m, Vector3(ns_cx, ftop + 0.025, corner_zc), berth_root, false, false)
	_prop_pbr_box(Vector3(ns_w, ns_h - 0.08, corner_dz - 0.02), frame_m, Vector3(ns_cx, ftop + 0.05 + (ns_h - 0.08) * 0.5, corner_zc), berth_root, true, true)
	_prop_pbr_box(Vector3(ns_w + 0.02, 0.034, corner_dz), wood_m, Vector3(ns_cx, ftop + ns_h - 0.017, corner_zc), berth_root, false, false)
	var ns_face_x := out_x + in_dir * (0.48 + ns_w + 0.01)
	for ndi in range(2):
		var ndy := ftop + 0.19 + float(ndi) * 0.24
		_prop_pbr_box(Vector3(0.022, 0.205, corner_dz - 0.08), frame_lt_m, Vector3(ns_face_x, ndy, corner_zc), berth_root, false, false)
		_add_bar_handle(berth_root, Vector3(ns_face_x + in_dir * 0.011, ndy + 0.012, corner_zc), 0.12, "z", Vector3(in_dir, 0.0, 0.0), steel_m, 0.0065)
	# Cylindrical tapered bedside reading lamp (per-crew Kelvin shade!)
	var lamp_x := out_x + in_dir * 0.74
	var lamp_z := corner_zc + 0.04
	_prop_cyl(0.058, 0.066, 0.022, frame_dk_m, Vector3(lamp_x, ftop + ns_h + 0.011, lamp_z), berth_root, Vector3.ZERO, false, 18)
	_prop_cyl(0.011, 0.015, 0.185, brass_m, Vector3(lamp_x, ftop + ns_h + 0.112, lamp_z), berth_root, Vector3.ZERO, false, 12)
	var shade_key := "linen_lampshade_%d_%d" % [roundi(lamp_warm.r * 100.0), roundi(lamp_warm.b * 100.0)]
	if not _emissive_mats.has(shade_key):
		var sm := StandardMaterial3D.new()
		var linen_tex := _make_pbr_tex_set("linen")
		sm.albedo_color = Color(0.95, 0.90, 0.82)
		sm.albedo_texture = linen_tex["albedo"]
		sm.normal_enabled = true
		sm.normal_texture = linen_tex["normal"]
		sm.normal_scale = 0.35
		sm.uv1_triplanar = true
		sm.uv1_scale = Vector3(8.0, 8.0, 8.0)
		sm.emission_enabled = true
		sm.emission = lamp_warm
		sm.emission_energy_multiplier = 1.05
		sm.roughness = 0.88
		_emissive_mats[shade_key] = sm
	_prop_cyl(0.068, 0.092, 0.155, _emissive_mats[shade_key], Vector3(lamp_x, ftop + ns_h + 0.242, lamp_z), berth_root, Vector3.ZERO, false, 20)
	_prop_cyl(0.010, 0.012, 0.018, brass_m, Vector3(lamp_x, ftop + ns_h + 0.326, lamp_z), berth_root, Vector3.ZERO, false, 10)
	if not empty_block2:
		var clk_x := out_x + in_dir * 0.94
		var clk_mesh := _mesh_superellipsoid(Vector3(0.115, 0.056, 0.046), 0.34, 0.34, false, 12, 8)
		_prop_mesh(clk_mesh, frame_dk_m, Vector3(clk_x, ftop + ns_h + 0.028, corner_zc + 0.09), berth_root, Vector3(-0.14, 0.0, 0.0), false)
		_emissive_box(Vector3(0.080, 0.022, 0.004), Color(0.14, 0.34, 0.22), Color(0.28, 0.86, 0.48), 1.20, Vector3(clk_x, ftop + ns_h + 0.030, corner_zc + 0.066), berth_root)
		var ns_book_yaw := PI * 0.5 if in_dir > 0.0 else -PI * 0.5
		_add_flat_classic_book(berth_root, Vector3(out_x + in_dir * 1.08, ftop + ns_h, corner_zc - 0.03), Vector2(0.155, 0.215), 0.028, ns_book_yaw - in_dir * 0.12, Color(0.30, 0.38, 0.30), gold_c, "MEDITATIONS", "M. AURELIUS")
		_add_ceramic_mug(berth_root, Vector3(out_x + in_dir * 0.92, ftop + ns_h, corner_zc - 0.085), Color(0.84, 0.82, 0.77), in_dir, false)

	# --- 3. SOUTH WALL BUILT-IN STORAGE & STUDY RUN (Trimmed: Wardrobe + ONE Sleek Left Bookcase + Open Desk + Entry Caddy!) ---
	var unit_h := 1.90

	# 3a. Full-Height 2-Year Crew Wardrobe-Chest (d in [1.34, 2.32], 0.98 m W x 0.54 m D x 1.90 m H)
	# Hollow upper hanging cabinet (chrome rod + hung crew garments) behind real outer-hinged swinging doors!
	var wd_w := 0.98
	var wd_d := 0.54
	var wd_cx := out_x + in_dir * 1.83
	var wd_cz := in_z0 + 0.02 + wd_d * 0.5
	var wd_front_z := in_z0 + 0.02 + wd_d
	var wd_wt := 0.028
	_prop_pbr_box(Vector3(wd_w - 0.06, 0.075, wd_d - 0.06), frame_dk_m, Vector3(wd_cx, ftop + 0.038, wd_cz - 0.02), berth_root, false, false)
	# Solid lower chest-of-drawers carcass (y in [0.075..0.965]) + hollow upper hanging carcass (y in [0.965..1.861], 3 mm below wood cap!)
	_prop_pbr_box(Vector3(wd_w, 0.890, wd_d), frame_m, Vector3(wd_cx, ftop + 0.520, wd_cz), berth_root, true, true)
	_prop_pbr_box(Vector3(wd_wt, 0.896, wd_d), frame_m, Vector3(wd_cx - (wd_w * 0.5 - wd_wt * 0.5), ftop + 1.413, wd_cz), berth_root, false, true)
	_prop_pbr_box(Vector3(wd_wt, 0.896, wd_d), frame_m, Vector3(wd_cx + (wd_w * 0.5 - wd_wt * 0.5), ftop + 1.413, wd_cz), berth_root, false, true)
	_prop_pbr_box(Vector3(wd_w - wd_wt * 2.0, 0.896, wd_wt), frame_m, Vector3(wd_cx, ftop + 1.413, wd_cz - wd_d * 0.5 + wd_wt * 0.5), berth_root, false, true)
	var wd_upper_col := StaticBody3D.new()
	wd_upper_col.name = "WardrobeUpperCollision"
	wd_upper_col.collision_layer = 1
	wd_upper_col.collision_mask = 0
	wd_upper_col.position = Vector3(wd_cx, ftop + 1.415, wd_cz)
	berth_root.add_child(wd_upper_col)
	var wd_ucs := CollisionShape3D.new()
	var wd_ubox := BoxShape3D.new()
	wd_ubox.size = Vector3(wd_w, 0.90, wd_d)
	wd_ucs.shape = wd_ubox
	wd_upper_col.add_child(wd_ucs)

	# Dark charcoal interior liner (inset 4 mm, stopped cleanly below top cap for zero Z-fighting) + chrome hanging rod
	_prop_pbr_box(Vector3(wd_w - wd_wt * 2.0 - 0.004, 0.012, wd_d - wd_wt - 0.008), frame_dk_m, Vector3(wd_cx, ftop + 0.971, wd_cz + wd_wt * 0.5), berth_root, false, false)
	_prop_pbr_box(Vector3(wd_w - wd_wt * 2.0 - 0.004, 0.876, 0.006), frame_dk_m, Vector3(wd_cx, ftop + 1.416, wd_cz - wd_d * 0.5 + wd_wt + 0.004), berth_root, false, false)
	_prop_pbr_box(Vector3(0.006, 0.876, wd_d - wd_wt - 0.012), frame_dk_m, Vector3(wd_cx - (wd_w * 0.5 - wd_wt - 0.004), ftop + 1.416, wd_cz + wd_wt * 0.5), berth_root, false, false)
	_prop_pbr_box(Vector3(0.006, 0.876, wd_d - wd_wt - 0.012), frame_dk_m, Vector3(wd_cx + (wd_w * 0.5 - wd_wt - 0.004), ftop + 1.416, wd_cz + wd_wt * 0.5), berth_root, false, false)
	var rod_y := ftop + 1.74
	var rod_z := wd_cz + 0.025
	_prop_cyl(0.010, 0.010, wd_w - wd_wt * 2.0 - 0.014, steel_m, Vector3(wd_cx, rod_y, rod_z), berth_root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	for fs: float in [-1.0, 1.0]:
		_prop_cyl(0.022, 0.022, 0.012, steel_m, Vector3(wd_cx + fs * (wd_w * 0.5 - wd_wt - 0.012), rod_y, rod_z), berth_root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	if not empty_block2:
		var duvet_col: Color = prof["duvet"] as Color
		var garment_cols: Array[Color] = [
			Color(0.22, 0.26, 0.33),
			duvet_col.darkened(0.08),
			Color(0.66, 0.60, 0.52),
			Color(0.32, 0.42, 0.48),
		]
		var garment_xs: Array[float] = [-0.32, -0.17, -0.02, 0.13]
		var garment_hs: Array[float] = [0.60, 0.55, 0.50, 0.57]
		for gi in range(4):
			var gx := wd_cx + garment_xs[gi]
			var gh := garment_hs[gi]
			var g_mat := _pbr_mat("knit" if gi == 2 else "linen", garment_cols[gi])
			var collar_mat := _pbr_mat("linen", garment_cols[gi].darkened(0.22))
			_prop_cyl(0.0035, 0.0035, 0.044, steel_m, Vector3(gx, rod_y - 0.020, rod_z), berth_root, Vector3.ZERO, false, 6)
			_prop_cyl(0.0045, 0.0045, 0.32, steel_m, Vector3(gx, rod_y - 0.046, rod_z), berth_root, Vector3(PI * 0.5, 0.0, 0.0), false, 6)
			var g_collar := _mesh_superellipsoid(Vector3(0.052, 0.048, 0.14), 0.45, 0.45, false, 10, 6)
			var g_mesh := _mesh_superellipsoid(Vector3(0.046, gh, 0.34), 0.36, 0.42, false, 12, 8)
			_prop_mesh(g_collar, collar_mat, Vector3(gx, rod_y - 0.056, rod_z), berth_root, Vector3.ZERO, false)
			_prop_mesh(g_mesh, g_mat, Vector3(gx, rod_y - 0.072 - gh * 0.5, rod_z), berth_root, Vector3.ZERO, false)
		# Compact folded sweater stack on right cavity floor
		var fold_mesh := _mesh_superellipsoid(Vector3(0.165, 0.052, 0.28), 0.36, 0.36, false, 10, 6)
		_prop_mesh(fold_mesh, _pbr_mat("knit", Color(0.56, 0.46, 0.38)), Vector3(wd_cx + 0.34, ftop + 1.005, rod_z), berth_root, Vector3.ZERO, false)
		_prop_mesh(fold_mesh, _pbr_mat("linen", Color(0.76, 0.74, 0.70)), Vector3(wd_cx + 0.34, ftop + 1.058, rod_z), berth_root, Vector3(0.0, 0.06, 0.0), false)

	_prop_pbr_box(Vector3(wd_w + 0.012, 0.036, wd_d + 0.014), wood_m, Vector3(wd_cx, ftop + unit_h - 0.018, wd_cz + 0.007), berth_root, false, false)
	_prop_pbr_box(Vector3(wd_w - 0.02, 0.028, 0.032), wood_dk_m, Vector3(wd_cx, ftop + 0.95, wd_front_z + 0.008), berth_root, false, false)
	for di in range(4):
		var dy := ftop + 0.185 + float(di) * 0.210
		_prop_pbr_box(Vector3(wd_w - 0.06, 0.184, 0.024), frame_lt_m, Vector3(wd_cx, dy, wd_front_z + 0.012), berth_root, false, false)
		for hx: float in [-0.22, 0.22]:
			_add_bar_handle(berth_root, Vector3(wd_cx + hx, dy + 0.018, wd_front_z + 0.024), 0.15, "x", Vector3(0.0, 0.0, 1.0), steel_m, 0.007)
	var door_panel_w := wd_w * 0.5 - 0.036
	var door_panel_h := 0.86
	var door_cy := ftop + 1.415
	var wd_door_pivots: Array[Node3D] = []
	for side_s: float in [-1.0, 1.0]:
		var hinge_x := wd_cx + side_s * (door_panel_w + 0.009)
		var piv := Node3D.new()
		piv.name = "WardrobeDoorL_Pivot" if side_s < 0.0 else "WardrobeDoorR_Pivot"
		piv.position = Vector3(hinge_x, door_cy, wd_front_z + 0.024)
		berth_root.add_child(piv)
		var local_dpx := -side_s * (door_panel_w * 0.5)
		_prop_pbr_box(Vector3(door_panel_w, door_panel_h, 0.024), frame_lt_m, Vector3(local_dpx, 0.0, -0.012), piv, false, false)
		_prop_pbr_box(Vector3(door_panel_w - 0.08, door_panel_h - 0.16, 0.008), frame_m, Vector3(local_dpx, -0.02, 0.001), piv, false, false)
		_add_bar_handle(piv, Vector3(-side_s * (door_panel_w - 0.039), -0.175, 0.0), 0.26, "y", Vector3(0.0, 0.0, 1.0), steel_m, 0.0075)
		for li in range(3):
			_prop_pbr_box(Vector3(door_panel_w - 0.12, 0.012, 0.010), frame_dk_m, Vector3(local_dpx, 0.335 + float(li) * 0.026, 0.002), piv, false, false)
		if (side_s < 0.0 and in_dir > 0.0) or (side_s > 0.0 and in_dir < 0.0):
			_prop_pbr_box(Vector3(0.12, 0.038, 0.006), steel_m, Vector3(local_dpx, 0.225, 0.003), piv, false, false)
		_mark_subtree_no_batch(piv)
		wd_door_pivots.append(piv)
	if _fixtures_ctrl != null and wd_door_pivots.size() == 2:
		var wd_key := "%s:berth%d" % [hab_name, berth_idx]
		_fixtures_ctrl.register_wardrobe(wd_key, wd_door_pivots[0], wd_door_pivots[1])
		if hab_name == "H2_PLAYER" and berth_idx == 4 and not empty_block2:
			_fixtures_ctrl.build_interactable(
				berth_root,
				"PlayerWardrobeInteractable",
				Vector3(wd_cx, door_cy, wd_front_z + 0.04),
				Vector3(wd_w, door_panel_h + 0.04, 0.14),
				"wardrobe",
				wd_key,
				"Open Wardrobe",
				"Close Wardrobe"
			)

	# 3b. ONE Sleek Bookcase to the Left of the Desk (d in [2.36..3.18]) + Open Desk (no bulky overhead bridge!)
	#     + Compact Entry Storage Caddy / Coat-Hook Strip / Boot Cubby beside the bedroom door (d in [4.68..5.46])!
	var shelf_w := 0.80
	var shelf_d := 0.34
	var b1_cx := out_x + in_dir * (2.36 + shelf_w * 0.5)
	var desk_cx := out_x + in_dir * 3.92
	_build_berth_bookcase(berth_root, b1_cx, shelf_w, shelf_d, unit_h, ftop, in_z0 + 0.02, frame_m, frame_dk_m, wood_m, steel_m, 11 + berth_idx * 7, true, not empty_block2)

	# Compact Entry Storage Caddy / Boot Cubby beside bedroom door (NO coat rack above it!)
	var caddy_root := Node3D.new()
	caddy_root.name = "BerthEntryCaddy"
	berth_root.add_child(caddy_root)
	var cd_w := 0.74
	var cd_d := 0.34
	var cd_cx := out_x + in_dir * (4.72 + cd_w * 0.5)
	var cd_cz := in_z0 + 0.02 + cd_d * 0.5
	# Low boot cubby bench (h = 0.46 m) + mid drop-tray shelf (h = 0.96 m), clean open wall above
	_prop_pbr_box(Vector3(cd_w, 0.44, cd_d), frame_m, Vector3(cd_cx, ftop + 0.22, cd_cz), caddy_root, true, true)
	_prop_pbr_box(Vector3(cd_w + 0.02, 0.034, cd_d + 0.02), wood_m, Vector3(cd_cx, ftop + 0.455, cd_cz), caddy_root, false, false)
	_prop_pbr_box(Vector3(cd_w - 0.08, 0.028, 0.22), wood_m, Vector3(cd_cx, ftop + 0.96, in_z0 + 0.13), caddy_root, false, false)

	# Wall-mounted Coat Rack moved strictly onto the DOOR WALL with 100% EMPTY FLOOR underneath!
	# (Clears sliding door opening door_z +/- 0.50m, light switch at in_z0 + 0.925m, and South corner fillet)
	var door_wall_x := door_x - in_dir * (WALL_T * 0.5)
	var coat_z := in_z0 + 0.46
	var coat_root := Node3D.new()
	coat_root.name = "BerthDoorCoatRack"
	berth_root.add_child(coat_root)
	_prop_pbr_box(Vector3(0.026, 0.085, 0.62), wood_dk_m, Vector3(door_wall_x - in_dir * 0.015, ftop + 1.56, coat_z), coat_root, false, false)
	for hk_i in range(4):
		var hkz := coat_z - 0.225 + float(hk_i) * 0.15
		_prop_cyl(0.008, 0.010, 0.055, steel_m, Vector3(door_wall_x - in_dir * 0.044, ftop + 1.56, hkz), coat_root, Vector3(0.0, 0.0, in_dir * (PI * 0.5 - 0.28)), false, 8)

	# Grained walnut workstation desk (generous open wall space above for framed personal art & pinboards!)
	var desk_w := 1.44
	var desk_d := 0.62
	var desk_h := 0.75
	var desk_cz := in_z0 + 0.02 + desk_d * 0.5
	var desk_top_y := ftop + desk_h + 0.021
	_prop_pbr_box(Vector3(desk_w, 0.042, desk_d), wood_m, Vector3(desk_cx, ftop + desk_h, desk_cz), berth_root, true, true)
	_prop_cyl(0.021, 0.021, desk_w, wood_m, Vector3(desk_cx, ftop + desk_h, in_z0 + 0.02 + desk_d), berth_root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_prop_pbr_box(Vector3(desk_w - 0.06, 0.34, 0.025), frame_dk_m, Vector3(desk_cx, ftop + desk_h - 0.19, in_z0 + 0.045), berth_root, false, false)
	for lx: float in [-desk_w * 0.5 + 0.04, desk_w * 0.5 - 0.04]:
		_prop_pbr_box(Vector3(0.04, desk_h, 0.04), frame_m, Vector3(desk_cx + lx, ftop + desk_h * 0.5, in_z0 + desk_d - 0.04), berth_root, false, false)
		_prop_pbr_box(Vector3(0.04, 0.04, desk_d - 0.06), frame_m, Vector3(desk_cx + lx, ftop + 0.04, desk_cz), berth_root, false, false)
	var ped_cx := out_x + in_dir * 3.41
	_prop_pbr_box(Vector3(0.38, desk_h - 0.06, desk_d - 0.08), frame_m, Vector3(ped_cx, ftop + (desk_h - 0.06) * 0.5, desk_cz - 0.02), berth_root, true, false)
	for pi in range(3):
		var py := ftop + 0.14 + float(pi) * 0.205
		_prop_pbr_box(Vector3(0.34, 0.175, 0.02), frame_lt_m, Vector3(ped_cx, py, in_z0 + desk_d - 0.04), berth_root, false, false)
		_add_bar_handle(berth_root, Vector3(ped_cx, py + 0.015, in_z0 + desk_d - 0.03), 0.10, "x", Vector3(0.0, 0.0, 1.0), steel_m, 0.006)
	var mon_cx := desk_cx + in_dir * 0.12
	if not empty_block2:
		var mat_mesh := _mesh_superellipsoid(Vector3(0.84, 0.006, 0.34), 0.18, 0.18, false, 16, 6)
		_prop_mesh(mat_mesh, leather_m, Vector3(mon_cx + in_dir * 0.04, desk_top_y + 0.003, in_z0 + 0.43), berth_root, Vector3.ZERO, false)
		var wrist_mesh := _mesh_superellipsoid(Vector3(0.37, 0.016, 0.064), 0.55, 0.38, true, 14, 8)
		_prop_mesh(wrist_mesh, leather_m, Vector3(mon_cx, desk_top_y + 0.008, in_z0 + 0.538), berth_root, Vector3.ZERO, false)
		var mon_z := in_z0 + 0.17
		var mon_cy := desk_top_y + 0.27
		_prop_pbr_box(Vector3(0.62, 0.36, 0.024), frame_dk_m, Vector3(mon_cx, mon_cy, mon_z), berth_root, false, false)
		_emissive_box(Vector3(0.576, 0.314, 0.006), Color(0.08, 0.11, 0.15), Color(0.08, 0.14, 0.21), 0.72, Vector3(mon_cx, mon_cy + 0.004, mon_z + 0.013), berth_root)
		_emissive_box(Vector3(0.562, 0.028, 0.004), Color(0.14, 0.22, 0.30), Color(0.18, 0.36, 0.52), 0.95, Vector3(mon_cx, mon_cy + 0.140, mon_z + 0.016), berth_root)
		_emissive_box(Vector3(0.145, 0.256, 0.004), Color(0.10, 0.16, 0.22), Color(0.12, 0.24, 0.36), 0.85, Vector3(mon_cx - 0.206, mon_cy - 0.012, mon_z + 0.016), berth_root)
		_emissive_box(Vector3(0.390, 0.128, 0.004), Color(0.11, 0.19, 0.25), Color(0.16, 0.34, 0.46), 0.90, Vector3(mon_cx + 0.080, mon_cy + 0.048, mon_z + 0.016), berth_root)
		_emissive_box(Vector3(0.390, 0.108, 0.004), Color(0.10, 0.15, 0.20), Color(0.14, 0.26, 0.36), 0.80, Vector3(mon_cx + 0.080, mon_cy - 0.082, mon_z + 0.016), berth_root)
		_emissive_box(Vector3(0.075, 0.012, 0.004), Color(0.75, 0.48, 0.22), Color(0.92, 0.58, 0.22), 1.35, Vector3(mon_cx + 0.220, mon_cy + 0.140, mon_z + 0.018), berth_root)
		_emissive_box(Vector3(0.010, 0.006, 0.004), Color(0.20, 0.85, 0.40), Color(0.24, 0.95, 0.46), 1.60, Vector3(mon_cx + 0.275, mon_cy - 0.168, mon_z + 0.013), berth_root)
		_prop_cyl(0.018, 0.024, 0.175, steel_m, Vector3(mon_cx, desk_top_y + 0.088, mon_z - 0.016), berth_root, Vector3.ZERO, false, 12)
		var base_mesh := _mesh_superellipsoid(Vector3(0.24, 0.016, 0.165), 0.28, 0.30, true, 14, 6)
		_prop_mesh(base_mesh, frame_dk_m, Vector3(mon_cx, desk_top_y + 0.008, mon_z), berth_root, Vector3.ZERO, false)
		_prop_pbr_box(Vector3(0.37, 0.015, 0.135), frame_dk_m, Vector3(mon_cx, desk_top_y + 0.011, in_z0 + 0.43), berth_root, false, false, Vector3(0.05, 0.0, 0.0))
		_prop_pbr_box(Vector3(0.34, 0.008, 0.110), frame_lt_m, Vector3(mon_cx, desk_top_y + 0.021, in_z0 + 0.425), berth_root, false, false, Vector3(0.05, 0.0, 0.0))
		var mouse_mesh := _mesh_superellipsoid(Vector3(0.064, 0.036, 0.108), 0.78, 0.70, true, 14, 8)
		_prop_mesh(mouse_mesh, frame_dk_m, Vector3(mon_cx + in_dir * 0.275, desk_top_y + 0.016, in_z0 + 0.45), berth_root, Vector3.ZERO, false)
		_prop_cyl(0.007, 0.007, 0.006, steel_m, Vector3(mon_cx + in_dir * 0.275, desk_top_y + 0.030, in_z0 + 0.422), berth_root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
		# Articulated tubular desk lamp (per-crew Kelvin shade!)
		var dl_x := desk_cx - in_dir * 0.58
		var dl_z := in_z0 + 0.15
		_prop_cyl(0.060, 0.066, 0.018, frame_dk_m, Vector3(dl_x, desk_top_y + 0.009, dl_z), berth_root, Vector3.ZERO, false, 16)
		_prop_cyl(0.009, 0.011, 0.24, frame_m, Vector3(dl_x, desk_top_y + 0.128, dl_z), berth_root, Vector3.ZERO, false, 10)
		_prop_cyl(0.014, 0.014, 0.022, brass_m, Vector3(dl_x, desk_top_y + 0.248, dl_z), berth_root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
		_prop_cyl(0.008, 0.008, 0.19, frame_m, Vector3(dl_x + in_dir * 0.082, desk_top_y + 0.262, dl_z + 0.036), berth_root, Vector3(0.0, -in_dir * 0.35, PI * 0.5 - in_dir * 0.14), false, 10)
		var hood_pos := Vector3(dl_x + in_dir * 0.165, desk_top_y + 0.242, dl_z + 0.072)
		var hood_rot := Vector3(0.18, 0.0, -in_dir * 0.22)
		_prop_cyl(0.026, 0.062, 0.086, frame_dk_m, hood_pos, berth_root, hood_rot, false, 16)
		var hood_down := Basis.from_euler(hood_rot) * Vector3(0.0, -0.036, 0.0)
		_prop_cyl(0.048, 0.048, 0.006, _emissive_mat(Color(0.96, 0.90, 0.78), lamp_warm, 1.35), hood_pos + hood_down, berth_root, hood_rot, false, 14)
		_add_pen_cup(berth_root, Vector3(desk_cx - in_dir * 0.38, desk_top_y, in_z0 + 0.16))
		if hab_name == "H2_PLAYER" and berth_idx == 4:
			# Dr. Harlan Reeves' iconic chipped cream TIST mug on Player's desk!
			if _mount_drinkware_glb(berth_root, DRINK_GLB_TIST_MUG, Vector3(desk_cx + in_dir * 0.55, desk_top_y, in_z0 + 0.25), 0.0 if in_dir >= 0.0 else PI, true) == null:
				_add_ceramic_mug(berth_root, Vector3(desk_cx + in_dir * 0.55, desk_top_y, in_z0 + 0.25), Color(0.90, 0.87, 0.80), in_dir, true)
		else:
			_add_ceramic_mug(berth_root, Vector3(desk_cx + in_dir * 0.55, desk_top_y, in_z0 + 0.25), Color(0.72, 0.36, 0.24), in_dir, true)
		# Zero-conflict modular per-berth polish hook (strictly skipped for empty Block 2 habs -> 0 MB extra GLB VRAM!)
		var berth_ctx := {
			"out_x": out_x,
			"door_x": door_x,
			"door_wall_x": door_wall_x,
			"in_dir": in_dir,
			"door_z": door_z,
			"in_z0": in_z0,
			"in_z1": in_z1,
			"ftop": ftop,
			"wall_s_z": in_z0 + 0.022,
			"wall_n_z": in_z1 - 0.022,
			"desk_cx": desk_cx,
			"desk_top_y": desk_top_y,
			"mon_cx": mon_cx,
			"ns_cx": ns_cx,
			"ns_top_y": ftop + ns_h,
			"ns_cz": corner_zc,
			"shelf_cx": b1_cx,
			"caddy_cx": cd_cx,
			"caddy_top_y": ftop + 0.472,
			"caddy_shelf_y": ftop + 0.974,
			"bed_cx": bed_cx,
			"bed_cz": bed_cz,
			"wall_t": WALL_T,
			"hab_name": hab_name,
			"berth_idx": berth_idx,
			"sb": self,
			"load_glb": Callable(self, "_load_berth_glb"),
		}
		var mod_path := _get_berth_mod_script_path(hab_name, berth_idx)
		if not mod_path.is_empty() and ResourceLoader.exists(mod_path):
			var mod_script: Variant = load(mod_path)
			if mod_script != null and mod_script.has_method("populate"):
				mod_script.call("populate", berth_root, berth_ctx)
			else:
				_add_berth_personal_props(berth_root, hab_name, berth_idx, out_x, in_dir, in_z0, in_z1, ftop, desk_cx, desk_top_y)
		else:
			_add_berth_personal_props(berth_root, hab_name, berth_idx, out_x, in_dir, in_z0, in_z1, ftop, desk_cx, desk_top_y)
	# Sculpted ergonomic swivel task chair facing South (-Z)
	_build_task_chair(berth_root, Vector3(mon_cx, ftop, in_z0 + 0.90), PI + in_dir * 0.12)

	# --- 4. WOVEN AREA RUG (bespoke per-crew palette!) ---
	var rug_cx := out_x + in_dir * 3.45
	var rug_cz := in_z0 + 1.60
	_prop_pbr_box(Vector3(3.24, 0.011, 1.14), rug_border_m, Vector3(rug_cx, ftop + 0.0055, rug_cz), berth_root, false, false)
	_prop_pbr_box(Vector3(3.06, 0.013, 0.98), rug_field_m, Vector3(rug_cx, ftop + 0.0065, rug_cz), berth_root, false, false)
	for rx: float in [-1.42, 1.42]:
		_prop_pbr_box(Vector3(0.055, 0.014, 0.98), rug_stripe_m, Vector3(rug_cx + rx, ftop + 0.007, rug_cz), berth_root, false, false)

	# Batch all static props inside this berth into tight room-scoped meshes
	_batch_static_boxes(berth_root)

func _build_h2_basement(
	hab_root: Node3D,
	has_west_tunnel: bool,
	has_east_tunnel: bool,
	hab_name_override: String = "",
	empty_block2: bool = false
) -> Node3D:
	var root := Node3D.new()
	root.name = "H2_Basement"
	root.add_to_group("review_basement")
	hab_root.add_child(root)
	var hname_b: String = hab_name_override if not hab_name_override.is_empty() else String(hab_root.name)
	var y0 := BASEMENT_Y
	var h := LIVING_Y - y0 # floor-to-ceiling: meets underside of living floor slab seamlessly
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	const BASEMENT_DOOR_H := 2.10
	var door_top_y := basement_top + BASEMENT_DOOR_H
	var header_h := (y0 + h) - door_top_y
	var sd: Dictionary = _stair_dims()
	var t2 := WALL_T * 0.5
	var wx0 := H2_X0 - t2
	var wx1 := H2_X1 + t2
	var wz0 := H2_Z0 - t2
	var wz1 := H2_Z1 + t2

	const LAB_Z := -0.8
	const NORTH_Z := 0.8
	var hall_w := (NORTH_Z - t2) - (LAB_Z + t2) # 1.30 m clear basement hallway diameter
	_floor(root, H2_X0, H2_X1, LAB_Z + t2, NORTH_Z - t2, y0, SPINE_FLOOR_COL, 2)
	if has_west_tunnel:
		_cur_hab_doors["tunnel_w"] = _add_prefab_door(root, Vector2(wx0, 0.0), basement_top, TUNNEL_DOOR_W, TUNNEL_DOOR_H, "HATCH", "x", 1.0)
	else:
		_draw_tunnel_rect(root, H2_X0, 1.0, basement_top, hall_w, BASEMENT_DOOR_H, "TUNNEL W")
	if has_east_tunnel:
		_cur_hab_doors["tunnel_e"] = _add_prefab_door(root, Vector2(wx1, 0.0), basement_top, TUNNEL_DOOR_W, TUNNEL_DOOR_H, "HATCH", "x", 1.0)
	else:
		_draw_tunnel_rect(root, H2_X1, -1.0, basement_top, hall_w, BASEMENT_DOOR_H, "TUNNEL E")

	# South labs: 4 equal bays (5.275 m clear interior width each); middle B|C divider aligned at x = 0.0
	const LAB_DIVS := [-5.575, 0.0, 5.575]
	const LAB_DOOR_HALF := 0.525
	var lab_doors := [
		(H2_X0 + (LAB_DIVS[0] - t2)) * 0.5,
		((LAB_DIVS[0] + t2) + (LAB_DIVS[1] - t2)) * 0.5,
		((LAB_DIVS[1] + t2) + (LAB_DIVS[2] - t2)) * 0.5,
		((LAB_DIVS[2] + t2) + H2_X1) * 0.5,
	]
	var lab_keys := ["lab_a", "lab_b", "lab_c", "player_lab"]
	var lab_jamb := LAB_DOOR_HALF
	var seg_start := wx0
	for li in range(lab_doors.size()):
		var dx: float = lab_doors[li]
		_wall_z(root, LAB_Z, seg_start, dx - lab_jamb, y0, h)
		_wall_z(root, LAB_Z, dx - lab_jamb, dx + lab_jamb, door_top_y, header_h)
		_cur_hab_doors[lab_keys[li]] = _add_prefab_door(root, Vector2(dx, LAB_Z), basement_top, LAB_DOOR_HALF * 2.0, BASEMENT_DOOR_H, "SLIDE", "z", 1.0)
		seg_start = dx + lab_jamb
	_wall_z(root, LAB_Z, seg_start, wx1, y0, h)

	# Lab dividers (floor-to-ceiling; embed into SHELL_S and LAB_N centerlines)
	# D-032 Unified Executive-Suite Floorplan: ALL habs (H1-H6) omit the x = +5.575
	# divider so B-03 + B-04 form one standardized 10.85 m x 4.22 m (~46 m2) double-width suite.
	var is_h1 := (hname_b == "H1")
	var is_h3 := (hname_b == "H3")
	for div_x: float in LAB_DIVS:
		if is_equal_approx(div_x, 5.575):
			continue
		_wall_x(root, div_x, wz0, LAB_Z, y0, h)
		_csg_t_into_z(div_x, LAB_Z, y0, h, true) # T:LAB_N|LAB_DIV (/SPINE flat)
		_csg_t_into_z(div_x, wz0, y0, h, false) # T:SHELL_S|LAB_DIV
	_csg_t_into_x(LAB_Z, wx0, y0, h, false) # T:SHELL_W|LAB_N (/LAB_A + /SPINE)
	_csg_t_into_x(LAB_Z, wx1, y0, h, true) # T:SHELL_E|LAB_N (/PLAYER_LAB + /SPINE)

	# South labs: B-01, B-02, and unified double-width B-03+B-04 Executive Suite across all habs
	_lab_bay(root, -11.0, LAB_DIVS[0], -5.1, LAB_Z, y0, h, Color(0.41, 0.44, 0.47), "CREW LAB A")
	_lab_bay(root, LAB_DIVS[0], LAB_DIVS[1], -5.1, LAB_Z, y0, h, Color(0.43, 0.42, 0.46), "CREW LAB B")
	var suite_floor_col := Color(0.42, 0.44, 0.45) if empty_block2 else (Color(0.39, 0.41, 0.45) if is_h1 else (Color(0.46, 0.41, 0.38) if is_h3 else Color(0.38, 0.45, 0.41)))
	var suite_title := "EXEC SUITE" if empty_block2 else ("MACHINE SHOP" if is_h1 else ("BASALT CERAMICS" if is_h3 else "AGRONOMY SUITE"))
	_lab_bay(root, LAB_DIVS[1], 11.0, -5.1, LAB_Z, y0, h, suite_floor_col, suite_title)

	# Physical anodized door plaques on basement spine walls beside discrete enclosed rooms
	var b_plaque_y := basement_top + 1.54
	var b_wall_off := WALL_T * 0.5 + 0.005
	var lab_specs: Array
	if empty_block2:
		var gen_acc := Color(0.44, 0.50, 0.54)
		lab_specs = [
			[lab_doors[0], "LAB B-01", "UNASSIGNED", gen_acc],
			[lab_doors[1], "LAB B-02", "UNASSIGNED", gen_acc],
			[lab_doors[2], "LAB B-03", "UNASSIGNED", gen_acc],
			[lab_doors[3], "LAB B-04", "UNASSIGNED", gen_acc],
		]
	elif is_h1:
		lab_specs = [
			[lab_doors[0], "NOC B-01", "NOC / TELEOPS", Color(0.82, 0.56, 0.18)],
			[lab_doors[1], "BAY B-02", "UTILITIES: WATER & POWER", Color(0.26, 0.54, 0.72)],
			[lab_doors[2], "FAB B-03", "MACHINE SHOP", Color(0.74, 0.52, 0.22)],
			[lab_doors[3], "FAB B-04", "MACHINE SHOP", Color(0.74, 0.52, 0.22)],
		]
	elif is_h3:
		lab_specs = [
			[lab_doors[0], "LAB B-01", "GEOPHYSICS", Color(0.26, 0.56, 0.72)],
			[lab_doors[1], "LAB B-02", "SUITS & ROBOTICS", Color(0.32, 0.60, 0.54)],
			[lab_doors[2], "FAB B-03", "BASALT CERAMICS", Color(0.76, 0.44, 0.24)],
			[lab_doors[3], "FAB B-04", "BASALT CERAMICS", Color(0.76, 0.44, 0.24)],
		]
	else:
		lab_specs = [
			[lab_doors[0], "LAB B-01", "SYNBIO & DMM", Color(0.24, 0.56, 0.36)],
			[lab_doors[1], "LAB B-02", "ANALYTICAL GEOCHEM", Color(0.32, 0.52, 0.66)],
			[lab_doors[2], "LAB B-03", "AGRONOMY SUITE", Color(0.28, 0.58, 0.42)],
			[lab_doors[3], "LAB B-04", "AGRONOMY SUITE", Color(0.28, 0.58, 0.42)],
		]
	for ls: Array in lab_specs:
		_add_wall_plaque(root, Vector3(float(ls[0]) - 0.76, b_plaque_y, LAB_Z + b_wall_off), 0.0, String(ls[1]), String(ls[2]), ls[3])

	# North-west rooms merge directly with SHELL_N (wz1) and share a continuous south wall (NORTH_Z)
	# NW corner: Storm Haven (−11.0..−6.7); East of it: Medical Room (−6.7..−2.4)
	const NORTH_DIV_X := -6.7
	const MED_EAST_X := -2.4
	var storm_door_x := (H2_X0 + NORTH_DIV_X) * 0.5
	var med_door_x := (NORTH_DIV_X + MED_EAST_X) * 0.5
	var storm_jamb := 0.5
	var med_jamb := LAB_DOOR_HALF

	# Continuous NORTH_Z crossbar from SHELL_W to MED_EAST_X, closing above both doors
	_wall_z(root, NORTH_Z, wx0, storm_door_x - storm_jamb, y0, h)
	_wall_z(root, NORTH_Z, storm_door_x - storm_jamb, storm_door_x + storm_jamb, door_top_y, header_h)
	_cur_hab_doors["storm_haven"] = _add_prefab_door(root, Vector2(storm_door_x, NORTH_Z), basement_top, 1.0, BASEMENT_DOOR_H, "HATCH", "z", 1.0)

	if is_h1:
		# H1 Rev 2.1: Dr. Samira's MED M-01 uses a positive-pressure glazed bulkhead facing the basement spine
		_wall_z(root, NORTH_Z, storm_door_x + storm_jamb, NORTH_DIV_X + t2, y0, h)
		var med_knee_h := (basement_top + 0.96) - y0 # solid lower wall up to +0.96 m above floor
		var med_glass_y0 := y0 + med_knee_h
		var med_glass_h := door_top_y - med_glass_y0 # clear clinical glass window 0.96..2.10 m
		var med_frame_m := _pbr_mat("brushed_steel", Color(0.68, 0.72, 0.75))
		var med_glass_m := StandardMaterial3D.new()
		med_glass_m.albedo_color = Color(0.72, 0.88, 0.92, 0.24)
		med_glass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		med_glass_m.roughness = 0.06
		med_glass_m.metallic = 0.08
		for wing: Array in [[NORTH_DIV_X + t2, med_door_x - med_jamb], [med_door_x + med_jamb, MED_EAST_X - t2]]:
			var wx_a: float = float(wing[0])
			var wx_b: float = float(wing[1])
			var w_len := wx_b - wx_a
			var w_cx := (wx_a + wx_b) * 0.5
			_wall_z(root, NORTH_Z, wx_a, wx_b, y0, med_knee_h)
			_wall_z(root, NORTH_Z, wx_a, wx_b, door_top_y, header_h)
			# Brushed-titanium positive-pressure bulkhead frame + center mullion + sealed glazing
			_prop_pbr_box(Vector3(w_len, 0.055, WALL_T + 0.02), med_frame_m, Vector3(w_cx, med_glass_y0 + 0.0275, NORTH_Z), root, false, false)
			_prop_pbr_box(Vector3(w_len, 0.055, WALL_T + 0.02), med_frame_m, Vector3(w_cx, door_top_y - 0.0275, NORTH_Z), root, false, false)
			for mx: float in [wx_a + 0.03, w_cx, wx_b - 0.03]:
				_prop_pbr_box(Vector3(0.055, med_glass_h, WALL_T * 0.65), med_frame_m, Vector3(mx, med_glass_y0 + med_glass_h * 0.5, NORTH_Z), root, false, false)
			var g_mi := MeshInstance3D.new()
			g_mi.name = "H1_MedGlassBulkhead"
			var g_bm := BoxMesh.new()
			g_bm.size = Vector3(w_len - 0.06, med_glass_h - 0.09, 0.024)
			g_mi.mesh = g_bm
			g_mi.material_override = med_glass_m
			g_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			g_mi.position = Vector3(w_cx, med_glass_y0 + med_glass_h * 0.5, NORTH_Z)
			g_mi.set_meta("no_batch", true)
			var g_body := StaticBody3D.new()
			g_body.collision_layer = 1
			g_body.collision_mask = 0
			var g_cs := CollisionShape3D.new()
			var g_bs := BoxShape3D.new()
			g_bs.size = Vector3(w_len, med_glass_h, 0.14)
			g_cs.shape = g_bs
			g_body.add_child(g_cs)
			g_mi.add_child(g_body)
			root.add_child(g_mi)
		_wall_z(root, NORTH_Z, med_door_x - med_jamb, med_door_x + med_jamb, door_top_y, header_h)
		_wall_z(root, NORTH_Z, MED_EAST_X - t2, MED_EAST_X, y0, h)
		_cur_hab_doors["medical"] = _add_prefab_door(root, Vector2(med_door_x, NORTH_Z), basement_top, LAB_DOOR_HALF * 2.0, BASEMENT_DOOR_H, "SLIDE", "z", 1.0)
	else:
		_wall_z(root, NORTH_Z, storm_door_x + storm_jamb, med_door_x - med_jamb, y0, h)
		_wall_z(root, NORTH_Z, med_door_x - med_jamb, med_door_x + med_jamb, door_top_y, header_h)
		_cur_hab_doors["medical"] = _add_prefab_door(root, Vector2(med_door_x, NORTH_Z), basement_top, LAB_DOOR_HALF * 2.0, BASEMENT_DOOR_H, "SLIDE", "z", 1.0)
		_wall_z(root, NORTH_Z, med_door_x + med_jamb, MED_EAST_X, y0, h)
	_add_wall_plaque(root, Vector3(storm_door_x + 0.76, b_plaque_y, NORTH_Z - b_wall_off), PI, "SHL S-01", "STORM HAVEN", Color(0.76, 0.56, 0.24))
	var n01_code := "MED M-01" if is_h1 else "LAB N-01"
	var n01_title := "UNASSIGNED" if empty_block2 else ("MEDBAY M-01" if is_h1 else ("HUMAN FACTORS" if is_h3 else "PETROLOGY & CORES"))
	var n01_col := Color(0.44, 0.50, 0.54) if empty_block2 else (Color(0.70, 0.30, 0.28) if is_h1 else (Color(0.58, 0.40, 0.66) if is_h3 else Color(0.62, 0.44, 0.28)))
	_add_wall_plaque(root, Vector3(med_door_x - 0.76, b_plaque_y, NORTH_Z - b_wall_off), PI, n01_code, n01_title, n01_col)

	# North-room vertical partitions (embed into NORTH_Z and SHELL_N)
	_wall_x(root, NORTH_DIV_X, NORTH_Z, wz1, y0, h)
	_wall_x(root, MED_EAST_X, NORTH_Z, wz1, y0, h)

	# T-junctions & outer L corner for north rooms
	_csg_t_into_x(NORTH_Z, wx0, y0, h, false) # T:SHELL_W|NORTH_Z (/SPINE + /STORM_HAVEN)
	_csg_t_into_z(NORTH_DIV_X, NORTH_Z, y0, h, false) # T:NORTH_Z|DIV (/STORM_HAVEN + /MEDICAL; /SPINE flat)
	_csg_t_into_z(NORTH_DIV_X, wz1, y0, h, true) # T:SHELL_N|DIV (/STORM_HAVEN + /MEDICAL)
	_csg_t_into_z(MED_EAST_X, wz1, y0, h, true) # T:SHELL_N|MED_E (/MEDICAL + /STORAGE)
	_csg_outer_l(MED_EAST_X, NORTH_Z, y0, h) # Medical SE outer L corner facing hallway/storage

	# Storm Haven (NW corner)
	_floor(root, H2_X0, NORTH_DIV_X, NORTH_Z, H2_Z1, y0, Color(0.31, 0.33, 0.36), 2)
	_fillet_room_corners(H2_X0, NORTH_DIV_X, NORTH_Z, H2_Z1, y0, h, false, true, true, false)

	# North-West Enclosed Bay N-01 (H1: Trauma Medbay M-01; H2: Kwame Petrology Lab; H3: Elena Human Factors Lab)
	var n01_floor_col := Color(0.51, 0.55, 0.56) if is_h1 else (Color(0.42, 0.41, 0.46) if is_h3 else Color(0.46, 0.42, 0.40))
	_floor(root, NORTH_DIV_X, MED_EAST_X, NORTH_Z, H2_Z1, y0, n01_floor_col, 2)
	_fillet_room_corners(NORTH_DIV_X, MED_EAST_X, NORTH_Z, H2_Z1, y0, h, true, true, true, false)

	# Open storage — spans east of Medical Room and meets spine floor flush at NORTH_Z - t2 (no E-W gap)
	_floor(root, MED_EAST_X, H2_X1, NORTH_Z - t2, H2_Z1, y0, SPINE_FLOOR_COL, 2)
	# Two cheap 3D-printed lavacrete support columns halfway between LAB_Z (-0.80) and SHELL_N (+5.50) -> z = 2.35
	for col_x: float in [2.35, 6.70]:
		var col_h := BASEMENT_CEIL_Y - y0
		var col_mi := MeshInstance3D.new()
		var col_m := CylinderMesh.new()
		col_m.top_radius = 0.20
		col_m.bottom_radius = 0.22
		col_m.height = col_h
		col_m.radial_segments = 24
		col_mi.mesh = col_m
		col_mi.material_override = _ensure_print_mat()
		col_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		col_mi.position = Vector3(col_x, y0 + col_h * 0.5, 2.35)
		var col_body := StaticBody3D.new()
		col_body.collision_layer = 1
		col_body.collision_mask = 0
		var col_cs := CollisionShape3D.new()
		var col_shape := CylinderShape3D.new()
		col_shape.radius = 0.21
		col_shape.height = col_h
		col_cs.shape = col_shape
		col_body.add_child(col_cs)
		col_mi.add_child(col_body)
		root.add_child(col_mi)
		# Flared bearing capital pad directly under steel girder
		_box(Vector3(0.56, 0.10, 0.56), Color(0.38, 0.36, 0.34), Vector3(col_x, BASEMENT_CEIL_Y - 0.14, 2.35), root, 1.0, false)
	return root

func _lab_bay(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	y0: float,
	h: float,
	color: Color,
	_title: String
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, color, 2)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var part_x0 := absf(x0 - H2_X0) > 0.05
	var part_x1 := absf(x1 - H2_X1) > 0.05
	_fillet_room_corners(x0, x1, z0, z1, y0, h, part_x0, part_x1, part_z0, true)

func _build_player_lab_fitout(parent: Node3D) -> void:
	## Clean, understated architectural cleanroom envelope for the full double-width H2 Player Agronomy Executive Suite
	## (unified B-03 + B-04, x in [0.15..11.00], z in [-5.10..-0.95]).
	## Keeps walls, ceiling, and floor uncluttered and spacious for Build Mode while strictly clearing
	## BOTH spine doors (x=2.26..3.31 and x=7.84..8.89) and BOTH wall switches (x=3.63 and x=9.20, z=-0.955).
	var lab_root := Node3D.new()
	lab_root.name = "PlayerLabFitout"
	parent.add_child(lab_root)

	var ftop := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m
	var ceil_y := BASEMENT_CEIL_Y # -0.15 m
	var x0 := 0.15
	var x1 := 11.00
	var z0 := -5.10
	var z1 := -0.95
	var wall_h := (ceil_y - 0.04) - ftop
	var wall_yc := ftop + wall_h * 0.5

	var panel_m := StandardMaterial3D.new()
	panel_m.albedo_color = Color(0.81, 0.84, 0.82)
	panel_m.roughness = 0.88
	panel_m.metallic = 0.0
	var trim_m := _pbr_mat("brushed_steel", Color(0.62, 0.65, 0.68))
	var base_m := _pbr_mat("powdercoat", Color(0.24, 0.27, 0.30))
	var p_t := 0.016

	# South cleanroom wall cladding + understated matte baseboard & thin vertical panel seams
	var s_len := (x1 - 0.20) - (x0 + 0.20)
	var s_cx := (x0 + x1) * 0.5
	_prop_pbr_box(Vector3(s_len, wall_h, p_t), panel_m, Vector3(s_cx, wall_yc, z0 + p_t * 0.5), lab_root, false, false)
	_prop_pbr_box(Vector3(s_len, 0.085, 0.022), base_m, Vector3(s_cx, ftop + 0.043, z0 + 0.011), lab_root, false, false)
	for sx: float in [1.85, 3.65, 5.575, 7.45, 9.25]:
		_prop_pbr_box(Vector3(0.016, wall_h, 0.020), trim_m, Vector3(sx, wall_yc, z0 + 0.010), lab_root, false, false)

	# West & East cleanroom wall cladding (leaves full 10.85 m x 4.15 m floor unobstructed for Build Mode)
	var ew_len := (z1 - 0.19) - (z0 + 0.20)
	var ew_cz := (z0 + z1) * 0.5
	for side_cfg: Array in [[x0 + p_t * 0.5, 1.0], [x1 - p_t * 0.5, -1.0]]:
		var wx: float = float(side_cfg[0])
		var in_s: float = float(side_cfg[1])
		_prop_pbr_box(Vector3(p_t, wall_h, ew_len), panel_m, Vector3(wx, wall_yc, ew_cz), lab_root, false, false)
		_prop_pbr_box(Vector3(0.022, 0.085, ew_len), base_m, Vector3(wx + in_s * 0.003, ftop + 0.043, ew_cz), lab_root, false, false)
		for sz: float in [-3.95, -2.15]:
			_prop_pbr_box(Vector3(0.020, wall_h, 0.016), trim_m, Vector3(wx + in_s * 0.002, wall_yc, sz), lab_root, false, false)

	# North cleanroom wall cladding flanking BOTH entry doors & clearing BOTH light switches (x=3.63 and x=9.20)
	for nw: Array in [[0.35, 2.12], [3.92, 7.68], [9.48, 10.80]]:
		var nx0: float = float(nw[0])
		var nx1: float = float(nw[1])
		var ncx := (nx0 + nx1) * 0.5
		var nl := nx1 - nx0
		_prop_pbr_box(Vector3(nl, wall_h, p_t), panel_m, Vector3(ncx, wall_yc, z1 - p_t * 0.5), lab_root, false, false)
		_prop_pbr_box(Vector3(nl, 0.085, 0.022), base_m, Vector3(ncx, ftop + 0.043, z1 - 0.011), lab_root, false, false)

func _build_empty_block2_basement_benches(parent: Node3D) -> void:
	## Bare factory-standard steel workbenches & empty industrial storage racks for unoccupied
	## Block 2 (H4 / H5 / H6) basements. Zero personal effects, zero custom NPC equipment!
	if parent == null:
		return
	var root := Node3D.new()
	root.name = "EmptyBasementBenches"
	parent.add_child(root)
	var ftop := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m
	var frame_m := _pbr_mat("powdercoat", Color(0.24, 0.27, 0.30))
	var top_m := _pbr_mat("brushed_steel", Color(0.66, 0.69, 0.72))
	var shelf_m := _pbr_mat("powdercoat", Color(0.32, 0.35, 0.39))

	# Standard bare steel lab workbenches (N-01, B-01, B-02, and twin benches along unified B-03+B-04 South wall)
	for b_cfg: Array in [
		[Vector3(-4.55, ftop, 4.55), 2.20, 0.78], # N-01 North wall
		[Vector3(-8.35, ftop, -4.52), 2.40, 0.78], # B-01 South wall
		[Vector3(-2.78, ftop, -4.52), 2.40, 0.78], # B-02 South wall
		[Vector3(2.85, ftop, -4.52), 2.50, 0.78], # B-03+B-04 West bench
		[Vector3(8.25, ftop, -4.52), 2.50, 0.78], # B-03+B-04 East bench
	]:
		var bp: Vector3 = b_cfg[0] as Vector3
		var bw: float = float(b_cfg[1])
		var bd: float = float(b_cfg[2])
		var bh := 0.88
		_prop_pbr_box(Vector3(bw, 0.045, bd), top_m, Vector3(bp.x, bp.y + bh, bp.z), root, true, true)
		_prop_pbr_box(Vector3(bw - 0.14, 0.028, bd - 0.14), shelf_m, Vector3(bp.x, bp.y + 0.24, bp.z), root, false, true)
		for lx: float in [bp.x - bw * 0.45, bp.x + bw * 0.45]:
			for lz: float in [bp.z - bd * 0.40, bp.z + bd * 0.40]:
				_prop_pbr_box(Vector3(0.055, bh - 0.02, 0.055), frame_m, Vector3(lx, bp.y + (bh - 0.02) * 0.5, lz), root, false, true)

	# Two bare empty 4-tier industrial steel shelving units in North-East bulk storage (zero crates/supplies)
	for sx: float in [3.50, 6.20]:
		var sz := 4.92
		var rw := 2.10
		var rd := 0.62
		var rh := 1.96
		for lx: float in [sx - rw * 0.48, sx + rw * 0.48]:
			for lz: float in [sz - rd * 0.46, sz + rd * 0.46]:
				_prop_pbr_box(Vector3(0.045, rh, 0.045), frame_m, Vector3(lx, ftop + rh * 0.5, lz), root, false, true)
		for sy: float in [0.16, 0.72, 1.28, 1.84]:
			_prop_pbr_box(Vector3(rw, 0.032, rd), shelf_m, Vector3(sx, ftop + sy, sz), root, sy < 0.25, true)
		# Single clean bounding collider for empty rack footprint
		var rcol := _box(Vector3(rw, rh, rd), Color(0.2, 0.2, 0.2), Vector3(sx, ftop + rh * 0.5, sz), root, 1.0, true)
		rcol.mesh = null

func _mark_subtree_no_batch(node: Node) -> void:
	if node is MeshInstance3D:
		(node as MeshInstance3D).set_meta("no_batch", true)
	for ch: Node in node.get_children():
		_mark_subtree_no_batch(ch)

func set_h1_gym_state(treadmill_in_use: bool, bike_in_use: bool, immediate: bool = false) -> void:
	## Smoothly deploys (0 deg flat on floor) or stows (+86/+82 deg flush against North wall)
	## Hab 1's ISS-inspired fold-away treadmill and cycle ergometer.
	_h1_gym_treadmill_in_use = treadmill_in_use
	_h1_gym_bike_in_use = bike_in_use
	_h1_gym_treadmill_target_deg = 0.0 if treadmill_in_use else 86.0
	_h1_gym_bike_target_deg = 0.0 if bike_in_use else 82.0
	if immediate:
		if _h1_gym_treadmill_pivot != null and is_instance_valid(_h1_gym_treadmill_pivot):
			_h1_gym_treadmill_pivot.rotation_degrees.x = _h1_gym_treadmill_target_deg
		if _h1_gym_bike_pivot != null and is_instance_valid(_h1_gym_bike_pivot):
			_h1_gym_bike_pivot.rotation_degrees.x = _h1_gym_bike_target_deg

func _build_h1_living_fitout(root: Node3D, ftop: float) -> void:
	## Hab 1 Rev 2.1 Living Deck upgrades (strictly clear of NW lounge colliders, airlock console & dining paths):
	## 1. Ruggedized EVA Mudroom / Boot & Tool Lockers flanking the +Z airlock vestibule.
	## 2. Overhead wall-mounted 687-Sol Wave 2 Countdown Board (H1_CountdownLabel, group "h1_countdown_board").
	## 3. Lived-in H1 Galley Cards Table touches + NW Lounge crew-rec touches (zero NW sofa collider changes).
	var fit := Node3D.new()
	fit.name = "H1_LivingFitout"
	root.add_child(fit)

	var steel_m := _pbr_mat("brushed_steel", Color(0.64, 0.67, 0.71))
	var steel_dk_m := _pbr_mat("brushed_steel", Color(0.32, 0.35, 0.39))
	var locker_m := _pbr_mat("powdercoat", Color(0.24, 0.27, 0.31))
	var locker_door_m := _pbr_mat("powdercoat", Color(0.33, 0.36, 0.40))
	var hazard_m := _pbr_mat("powdercoat", Color(0.84, 0.60, 0.16))
	var eva_org_m := _pbr_mat("powdercoat", Color(0.76, 0.34, 0.16))
	var rubber_m := _pbr_mat("rubber", Color(0.14, 0.15, 0.17))
	var wood_m := _pbr_mat("wood", Color(0.54, 0.41, 0.30))
	var bezel_m := _pbr_mat("powdercoat", Color(0.14, 0.15, 0.18))
	var ceramic_m := _pbr_mat("ceramic", Color(0.84, 0.80, 0.74))

	# --- 1. RUGGEDIZED EVA MUDROOM / BOOT & TOOL LOCKERS FLANKING +Z AIRLOCK VESTIBULE ---
	# West EVA Suit & Boot Locker Bank: x in [-4.25..-2.45], z in [4.96..5.48]
	# East EVA Field-Tool & Sample Locker Bank: x in [+2.45..+4.05], z in [4.96..5.48]
	for bank: Array in [
		[-3.35, 1.80, 4, "EVA SUIT & BOOT LOCKERS"],
		[3.25, 1.60, 3, "EVA FIELD TOOLS & SAMPLES"],
	]:
		var bx: float = float(bank[0])
		var bw: float = float(bank[1])
		var bays: int = int(bank[2])
		var bz := 5.22
		var bh := 2.02
		# Heavy bolted steel locker carcass + yellow hazard dust-kickplate
		_prop_pbr_box(Vector3(bw, bh, 0.48), locker_m, Vector3(bx, ftop + bh * 0.5, bz), fit, true, true)
		_prop_pbr_box(Vector3(bw + 0.02, 0.09, 0.50), hazard_m, Vector3(bx, ftop + 0.045, bz), fit, false, false)
		var bay_w := (bw - 0.08) / float(bays)
		for bi in range(bays):
			var cx := bx - bw * 0.5 + 0.04 + (float(bi) + 0.5) * bay_w
			_prop_pbr_box(Vector3(bay_w - 0.03, bh - 0.22, 0.024), locker_door_m, Vector3(cx, ftop + 1.06, bz - 0.245), fit, false, false)
			_add_bar_handle(fit, Vector3(cx + bay_w * 0.28, ftop + 1.08, bz - 0.260), 0.22, "y", Vector3(0.0, 0.0, -1.0), steel_m, 0.008)
			# Ventilated drying louvers at top & boot-dryer vent at bottom
			for ly: float in [1.74, 1.80, 1.86, 0.28, 0.34]:
				_prop_pbr_box(Vector3(bay_w - 0.14, 0.016, 0.012), steel_dk_m, Vector3(cx, ftop + ly, bz - 0.258), fit, false, false)
		# Low mudroom donning bench + slotted boot grate right in front (z = 4.68)
		_prop_pbr_box(Vector3(bw - 0.12, 0.042, 0.36), wood_m, Vector3(bx, ftop + 0.44, 4.72), fit, true, true)
		for lx: float in [bx - bw * 0.38, bx + bw * 0.38]:
			_prop_pbr_box(Vector3(0.045, 0.42, 0.32), steel_dk_m, Vector3(lx, ftop + 0.21, 4.72), fit, false, true)
		_prop_pbr_box(Vector3(bw - 0.24, 0.025, 0.30), rubber_m, Vector3(bx, ftop + 0.08, 4.72), fit, false, false)
		# Spare EVA boots (West) or ruggedized orange sample cases (East) under bench
		if bx < 0.0:
			for boot_x: float in [bx - 0.52, bx - 0.34, bx + 0.32, bx + 0.50]:
				_prop_pbr_box(Vector3(0.11, 0.24, 0.24), rubber_m, Vector3(boot_x, ftop + 0.21, 4.72), fit, false, false)
		else:
			for case_x: float in [bx - 0.38, bx + 0.36]:
				_prop_pbr_box(Vector3(0.42, 0.22, 0.28), eva_org_m, Vector3(case_x, ftop + 0.20, 4.72), fit, false, false)
				_prop_pbr_box(Vector3(0.12, 0.03, 0.03), steel_m, Vector3(case_x, ftop + 0.24, 4.57), fit, false, false)

	# --- 2. NE GALLEY / BRIEFING AREA: 687-SOL WAVE 2 COUNTDOWN BOARD ---
	# Mounted prominently on SHELL_N (z = 5.45, facing South -Z) above the shared Dining & Cards Table
	var cb_x := 6.20
	var cb_y := ftop + 1.68
	var cb_z := 5.45
	_prop_pbr_box(Vector3(2.15, 0.92, 0.055), bezel_m, Vector3(cb_x, cb_y, cb_z), fit, false, true)
	_emissive_box(Vector3(2.03, 0.80, 0.012), Color(0.05, 0.09, 0.13), Color(0.06, 0.14, 0.20), 0.45, Vector3(cb_x, cb_y, cb_z - 0.030), fit)
	_emissive_box(Vector3(2.03, 0.032, 0.014), Color(0.85, 0.52, 0.12), Color(0.95, 0.58, 0.14), 1.35, Vector3(cb_x, cb_y + 0.385, cb_z - 0.032), fit)

	var cd_lbl := Label3D.new()
	cd_lbl.name = "H1_CountdownLabel"
	cd_lbl.add_to_group("h1_countdown_board")
	cd_lbl.text = "WAVE 2  ·  H4–H6 ARRIVAL COUNTDOWN\n687 SOLS REMAINING\nSOL 001  ·  PHASE 1 SITE PREP  ·  BUS 500V NOMINAL"
	cd_lbl.font_size = 42
	cd_lbl.pixel_size = 0.0020
	cd_lbl.modulate = Color(0.96, 0.88, 0.72)
	cd_lbl.outline_size = 4
	cd_lbl.outline_modulate = Color(0.04, 0.06, 0.09)
	cd_lbl.position = Vector3(cb_x, cb_y - 0.02, cb_z - 0.042)
	cd_lbl.rotation = Vector3(0.0, PI, 0.0)
	fit.add_child(cd_lbl)

	# Lived-in Dining & Cards Table accents (tabletop at x=5.55, z=3.55, y=ftop+0.783)
	var card_deck_m := _pbr_mat("ceramic", Color(0.82, 0.22, 0.20))
	var card_wht_m := _pbr_mat("ceramic", Color(0.94, 0.92, 0.88))
	_prop_pbr_box(Vector3(0.068, 0.024, 0.092), card_deck_m, Vector3(6.22, ftop + 0.795, 3.50), fit, false, false, Vector3(0.0, 0.18, 0.0))
	for ci in range(4):
		var ca := float(ci) * 0.42 - 0.55
		_prop_pbr_box(Vector3(0.064, 0.004, 0.088), card_wht_m, Vector3(6.04 + float(ci) * 0.032, ftop + 0.786 + float(ci) * 0.001, 3.62 + (ci % 2) * 0.04), fit, false, false, Vector3(0.0, ca, 0.0))
	_add_ceramic_mug(fit, Vector3(4.86, ftop + 0.783, 3.32), Color(0.84, 0.80, 0.74), 1.0, true)
	_add_ceramic_mug(fit, Vector3(6.14, ftop + 0.783, 3.78), Color(0.56, 0.64, 0.68), -1.0, true)
	# Borosilicate water tumbler on H1 galley counter (strictly non-empty Block 1)
	_mount_drinkware_glb(fit, DRINK_GLB_GLASS_TUMBLER, Vector3(10.52, ftop + 0.90, 3.22), 0.0, true)

	# --- 3. NW LOUNGE REC DETAIL (zero colliders inside NW lounge sofa test box!) ---
	# Mateo's Acoustic Corner: sleek empty A-frame wire guitar stand tucked beside South end of SHELL_W media console
	# (Mateo carries his acoustic guitar from H1 B3 wall mount!)
	var g_x := -10.65
	var g_z := 2.10
	for sx: float in [-0.12, 0.12]:
		_prop_cyl(0.008, 0.008, 0.44, bezel_m, Vector3(g_x, ftop + 0.20, g_z + sx), fit, Vector3(sx * 0.35, 0.0, 0.22), false, 8)
		_prop_cyl(0.008, 0.008, 0.32, bezel_m, Vector3(g_x - 0.10, ftop + 0.14, g_z + sx), fit, Vector3(0.0, 0.0, -0.45), false, 8)
	_prop_cyl(0.009, 0.009, 0.26, bezel_m, Vector3(g_x - 0.04, ftop + 0.39, g_z), fit, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
	# Worn deck of cards & stoneware mug accent on H1 coffee table (-8.78, +3.45)
	_prop_pbr_box(Vector3(0.068, 0.022, 0.092), card_deck_m, Vector3(-8.76, ftop + 0.434, 3.50), fit, false, false, Vector3(0.0, -0.24, 0.0))
	for ci in range(3):
		_prop_pbr_box(Vector3(0.064, 0.004, 0.088), card_wht_m, Vector3(-8.66 + float(ci) * 0.024, ftop + 0.425 + float(ci) * 0.001, 3.62 + float(ci) * 0.025), fit, false, false, Vector3(0.0, 0.28 * float(ci) - 0.20, 0.0))

	# --- 4. WEST MUDROOM APRON: LOW RUBBER BOOT TRAY + 0 KG PEEK KEY/DOSIMETER PEG STRIP ---
	# Low dark-rubber dust-catch worn-boot tray in front of West mudroom bench (x in [-4.25..-2.45])
	_prop_pbr_box(Vector3(1.56, 0.016, 0.36), rubber_m, Vector3(-3.35, ftop + 0.008, 4.32), fit, false, false)
	for rz: float in [4.145, 4.495]:
		_prop_pbr_box(Vector3(1.56, 0.028, 0.016), rubber_m, Vector3(-3.35, ftop + 0.014, rz), fit, false, false)
	for rx: float in [-4.122, -2.578]:
		_prop_pbr_box(Vector3(0.016, 0.028, 0.36), rubber_m, Vector3(rx, ftop + 0.014, 4.32), fit, false, false)
	# 0 kg PEEK-printed amber-tan key/dosimeter peg strip mounted on SHELL_N beside West lockers
	var peek_m := _pbr_mat("ceramic", Color(0.68, 0.56, 0.38))
	_prop_pbr_box(Vector3(0.56, 0.11, 0.024), peek_m, Vector3(-4.58, ftop + 1.48, 5.46), fit, false, false)
	for pi in range(6):
		var px := -4.80 + float(pi) * 0.088
		_prop_cyl(0.005, 0.006, 0.042, peek_m, Vector3(px, ftop + 1.47, 5.432), fit, Vector3(PI * 0.40, 0.0, 0.0), false, 8)
		if pi < 3:
			# Hanging personal radiation dosimeter fob
			_prop_pbr_box(Vector3(0.032, 0.056, 0.014), hazard_m if pi == 0 else locker_door_m, Vector3(px, ftop + 1.40, 5.430), fit, false, false)

	# --- 5. RECLAIMED SOUTH WALL B2_N: ARCADIA CONSTRUCTION MAP & EVA SAFETY TALLY BOARD (-8.80, +1.50, +0.48) ---
	var board_root := Node3D.new()
	board_root.name = "H1_ArcadiaMapAndSafetyBoard"
	fit.add_child(board_root)
	var b_z := 0.48
	var b_y := ftop + 1.50
	# Left panel: Framed MRO HiRISE Arcadia Outpost Progress Map (-9.28)
	var map_x := -9.28
	var map_bg_m := _pbr_mat("ceramic", Color(0.64, 0.38, 0.24))
	var map_grid_m := _pbr_mat("powdercoat", Color(0.42, 0.24, 0.15))
	_prop_pbr_box(Vector3(1.08, 0.78, 0.034), bezel_m, Vector3(map_x, b_y, b_z), board_root, false, true)
	_prop_pbr_box(Vector3(1.00, 0.70, 0.014), map_bg_m, Vector3(map_x, b_y, b_z + 0.016), board_root, false, false)
	for gx: float in [-0.30, 0.0, 0.30]:
		_prop_pbr_box(Vector3(0.006, 0.66, 0.004), map_grid_m, Vector3(map_x + gx, b_y, b_z + 0.025), board_root, false, false)
	for gy: float in [-0.18, 0.0, 0.18]:
		_prop_pbr_box(Vector3(0.96, 0.006, 0.004), map_grid_m, Vector3(map_x, b_y + gy, b_z + 0.025), board_root, false, false)
	# Colored site map pins: H1-H3 (green), H4-H6 (amber), FSP (red), PAD 1/2 (blue)
	var map_pins := [
		[Vector2(-0.12, -0.04), Color(0.24, 0.78, 0.42)],
		[Vector2(0.00, -0.04), Color(0.24, 0.78, 0.42)],
		[Vector2(0.12, -0.04), Color(0.24, 0.78, 0.42)],
		[Vector2(-0.12, 0.10), Color(0.94, 0.68, 0.18)],
		[Vector2(0.00, 0.10), Color(0.94, 0.68, 0.18)],
		[Vector2(0.12, 0.10), Color(0.94, 0.68, 0.18)],
		[Vector2(-0.34, 0.20), Color(0.88, 0.22, 0.18)],
		[Vector2(0.34, -0.18), Color(0.24, 0.56, 0.90)],
	]
	for mp: Array in map_pins:
		var off: Vector2 = mp[0]
		var pcol: Color = mp[1]
		var pm := _pbr_mat("ceramic", pcol)
		_prop_cyl(0.014, 0.014, 0.016, pm, Vector3(map_x + off.x, b_y + off.y, b_z + 0.032), board_root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	var map_lbl := Label3D.new()
	map_lbl.name = "H1_ArcadiaMapLabel"
	map_lbl.text = "ARCADIA PLANITIA · SITE PROGRESS\n■ H1–H3   ■ H4–H6   ■ FSP   ■ PAD 1/2"
	map_lbl.font_size = 24
	map_lbl.pixel_size = 0.0014
	map_lbl.modulate = Color(0.96, 0.92, 0.84)
	map_lbl.outline_size = 4
	map_lbl.outline_modulate = Color(0.10, 0.06, 0.04)
	map_lbl.position = Vector3(map_x, b_y - 0.28, b_z + 0.029)
	board_root.add_child(map_lbl)

	# Right panel: Magnetic Safety Tally Board (-8.18) with exact Director header
	var saf_x := -8.18
	var saf_bg_m := _pbr_mat("ceramic", Color(0.93, 0.94, 0.95))
	var saf_hdr_m := _pbr_mat("powdercoat", Color(0.14, 0.26, 0.42))
	_prop_pbr_box(Vector3(0.92, 0.78, 0.034), steel_m, Vector3(saf_x, b_y, b_z), board_root, false, true)
	_prop_pbr_box(Vector3(0.86, 0.72, 0.014), saf_bg_m, Vector3(saf_x, b_y, b_z + 0.016), board_root, false, false)
	_prop_pbr_box(Vector3(0.86, 0.22, 0.016), saf_hdr_m, Vector3(saf_x, b_y + 0.25, b_z + 0.018), board_root, false, false)
	_prop_pbr_box(Vector3(0.86, 0.032, 0.018), hazard_m, Vector3(saf_x, b_y + 0.13, b_z + 0.019), board_root, false, false)
	var saf_hdr_lbl := Label3D.new()
	saf_hdr_lbl.name = "H1_SafetyHeaderLabel"
	saf_hdr_lbl.text = "SOLS SINCE LAST INCIDENT\nREQUIRING EVA"
	saf_hdr_lbl.font_size = 30
	saf_hdr_lbl.pixel_size = 0.00145
	saf_hdr_lbl.modulate = Color(0.98, 0.96, 0.90)
	saf_hdr_lbl.outline_size = 3
	saf_hdr_lbl.outline_modulate = Color(0.05, 0.10, 0.18)
	saf_hdr_lbl.position = Vector3(saf_x, b_y + 0.25, b_z + 0.031)
	board_root.add_child(saf_hdr_lbl)

	var saf_sol_lbl := Label3D.new()
	saf_sol_lbl.name = "H1_SafetyBoardLabel"
	saf_sol_lbl.add_to_group("h1_safety_board")
	saf_sol_lbl.text = "047"
	saf_sol_lbl.font_size = 64
	saf_sol_lbl.pixel_size = 0.0020
	saf_sol_lbl.modulate = Color(0.10, 0.36, 0.20)
	saf_sol_lbl.outline_size = 2
	saf_sol_lbl.outline_modulate = Color(0.86, 0.90, 0.88)
	saf_sol_lbl.position = Vector3(saf_x, b_y - 0.04, b_z + 0.030)
	board_root.add_child(saf_sol_lbl)
	_h1_safety_sol_lbl = saf_sol_lbl

	var saf_sub_lbl := Label3D.new()
	saf_sub_lbl.name = "H1_SafetyBoardSubtitle"
	saf_sub_lbl.text = "SOLS · ZERO UNPLANNED EVA"
	saf_sub_lbl.font_size = 20
	saf_sub_lbl.pixel_size = 0.00145
	saf_sub_lbl.modulate = Color(0.14, 0.32, 0.22)
	saf_sub_lbl.outline_size = 0
	saf_sub_lbl.position = Vector3(saf_x, b_y - 0.24, b_z + 0.030)
	board_root.add_child(saf_sub_lbl)

	# --- 6. DR. SAMIRA'S WALL-MOUNTED TEA & FIRST-AID SHELF (-6.00, +1.18, +0.48; floor 100% open!) ---
	var sam_root := Node3D.new()
	sam_root.name = "H1_SamiraTeaFirstAidShelf"
	fit.add_child(sam_root)
	var sm_x := -6.00
	var sm_y := ftop + 1.18
	_prop_pbr_box(Vector3(1.12, 0.028, 0.22), steel_m, Vector3(sm_x, sm_y, 0.57), sam_root, false, true)
	_prop_pbr_box(Vector3(1.12, 0.09, 0.020), steel_dk_m, Vector3(sm_x, sm_y + 0.04, 0.475), sam_root, false, false)
	for brx: float in [sm_x - 0.44, sm_x + 0.44]:
		_prop_pbr_box(Vector3(0.024, 0.12, 0.18), steel_dk_m, Vector3(brx, sm_y - 0.065, 0.55), sam_root, false, false)
	# Mint-tea tins (left side of shelf)
	var tin_cols := [Color(0.24, 0.54, 0.42), Color(0.84, 0.78, 0.62), Color(0.24, 0.36, 0.52)]
	for ti in range(3):
		var tin_m := _pbr_mat("powdercoat", tin_cols[ti])
		_prop_cyl(0.044, 0.044, 0.125, tin_m, Vector3(sm_x - 0.40 + float(ti) * 0.11, sm_y + 0.076, 0.57), sam_root, Vector3.ZERO, false, 14)
		_prop_cyl(0.046, 0.046, 0.016, steel_m, Vector3(sm_x - 0.40 + float(ti) * 0.11, sm_y + 0.144, 0.57), sam_root, Vector3.ZERO, false, 14)
	# Insulated stainless travel thermoses (center of Samira's tea shelf, flush on top surface sm_y + 0.014)
	for mi in range(2):
		if _mount_drinkware_glb(sam_root, DRINK_GLB_TRAVEL_THERMOS, Vector3(sm_x - 0.02 + float(mi) * 0.11, sm_y + 0.014, 0.57), float(mi) * 0.7 - 0.35) == null:
			_prop_cyl(0.038, 0.036, 0.11, steel_m, Vector3(sm_x - 0.02 + float(mi) * 0.11, sm_y + 0.068, 0.57), sam_root, Vector3.ZERO, false, 12)
	# Compact white & red-cross living-deck First-Aid / Eyewash kit (right side)
	var fa_wht_m := _pbr_mat("ceramic", Color(0.95, 0.96, 0.97))
	var fa_red_m := _pbr_mat("powdercoat", Color(0.84, 0.12, 0.12))
	_prop_pbr_box(Vector3(0.28, 0.21, 0.14), fa_wht_m, Vector3(sm_x + 0.34, sm_y + 0.119, 0.57), sam_root, false, true)
	_prop_pbr_box(Vector3(0.11, 0.034, 0.008), fa_red_m, Vector3(sm_x + 0.34, sm_y + 0.125, 0.644), sam_root, false, false)
	_prop_pbr_box(Vector3(0.034, 0.11, 0.008), fa_red_m, Vector3(sm_x + 0.34, sm_y + 0.125, 0.644), sam_root, false, false)

func _refresh_h1_safety_board(sol: int) -> void:
	_h1_safety_last_sol = sol
	if _h1_safety_sol_lbl == null or not is_instance_valid(_h1_safety_sol_lbl):
		return
	var safe_sols: int = maxi(1, 46 + sol)
	_h1_safety_sol_lbl.text = "%03d" % safe_sols

func _disable_glass_shadows_recursive(node: Node) -> void:
	if node is GeometryInstance3D:
		var nm := String(node.name).to_lower()
		if nm.find("glass") >= 0 or nm.find("emissive") >= 0 or nm.find("bottlebody") >= 0:
			(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for ch in node.get_children():
		_disable_glass_shadows_recursive(ch)

func _mount_drinkware_glb(
	parent: Node3D,
	res_path: String,
	base_pos: Vector3,
	rot_y: float = 0.0,
	show_liquid: bool = true,
	tint_node: String = "",
	tint_col: Color = Color(-1.0, -1.0, -1.0)
) -> Node3D:
	## Instantiates a hollow drinkware hero GLB via shared GlbAssetCache (origin y = 0 flush at base),
	## disables shadows on translucent glass/bottle bodies, toggles LiquidSurface, and optionally applies
	## a lightweight shallow-duplicated glaze albedo tint (zero extra texture VRAM).
	var inst := _try_mount_living_glb(parent, res_path.get_file().get_basename(), res_path, base_pos, rot_y)
	if inst == null:
		return null
	# Tiny drinkware props (~2-3k tris each x dozens) skip shadow casting to keep indoor shadow-atlas cost lean
	_disable_all_shadows_recursive(inst)
	var liq := inst.find_child("LiquidSurface", true, false) as Node3D
	if liq != null:
		liq.visible = show_liquid
	if not tint_node.is_empty() and tint_col.r >= 0.0:
		var body_mi := inst.find_child(tint_node, true, false) as MeshInstance3D
		if body_mi != null and body_mi.mesh != null and body_mi.mesh.get_surface_count() > 0:
			var orig_m: Material = body_mi.get_active_material(0)
			if orig_m == null:
				orig_m = body_mi.mesh.surface_get_material(0)
			if orig_m is StandardMaterial3D:
				var tinted := (orig_m as StandardMaterial3D).duplicate(false) as StandardMaterial3D
				tinted.albedo_color = tint_col
				body_mi.set_surface_override_material(0, tinted)
	return inst

func _try_mount_living_glb(
	parent: Node3D,
	node_name: String,
	res_path: String,
	local_pos: Vector3,
	local_rot_y: float = 0.0
) -> Node3D:
	## Smart hero centerpiece loader: uses shared GlbAssetCache when promoted to res://assets/props/living/,
	## marks subtree no_batch, and disables cast_shadow on any *Glass* / *Emissive* subnodes.
	var exists := ResourceLoader.exists(res_path) or FileAccess.file_exists(res_path) or FileAccess.file_exists(ProjectSettings.globalize_path(res_path))
	if not exists:
		return null
	var inst: Node3D = GlbAssetCacheScript.instantiate_glb(res_path, GlbAssetCacheScript.DEFAULT_MAX_TEXTURE_DIM)
	if inst == null:
		return null
	inst.name = node_name
	inst.position = local_pos
	inst.rotation = Vector3(0.0, local_rot_y, 0.0)
	_mark_subtree_no_batch(inst)
	_disable_glass_shadows_recursive(inst)
	parent.add_child(inst)
	return inst

func _disable_all_shadows_recursive(node: Node) -> void:
	if node is GeometryInstance3D:
		(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for ch in node.get_children():
		_disable_all_shadows_recursive(ch)

func set_ssao_ssil_enabled(enabled: bool) -> void:
	if _world_env != null and is_instance_valid(_world_env) and _world_env.environment != null:
		_world_env.environment.ssao_enabled = enabled
		_world_env.environment.ssil_enabled = enabled

func get_ssao_ssil_enabled() -> bool:
	if _world_env != null and is_instance_valid(_world_env) and _world_env.environment != null:
		return _world_env.environment.ssao_enabled or _world_env.environment.ssil_enabled
	return false

func _mount_lab_hero_glb(
	parent: Node3D,
	node_name: String,
	res_path: String,
	local_pos: Vector3,
	local_rot_y: float,
	col_size: Vector3
) -> Node3D:
	## Mounts a promoted basement lab hero GLB via shared GlbAssetCache, tags subtree no_batch,
	## disables shadows on *Glass* & *Emissive* subnodes, and attaches a clean Layer-1 StaticBody3D collider.
	var inst := _try_mount_living_glb(parent, node_name, res_path, local_pos, local_rot_y)
	if inst == null:
		return null
	if col_size != Vector3.ZERO:
		var body := StaticBody3D.new()
		body.name = node_name + "_Collider"
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = col_size
		col.shape = shape
		col.position = Vector3(0.0, col_size.y * 0.5, 0.0)
		body.add_child(col)
		inst.add_child(body)
	return inst

func _clear_children(node: Node) -> void:
	if node == null:
		return
	for ch in node.get_children():
		node.remove_child(ch)
		ch.queue_free()

func _prune_children_in_xz_rect(parent: Node3D, x0: float, x1: float, z0: float, z1: float) -> void:
	if parent == null:
		return
	var to_remove: Array[Node] = []
	for ch in parent.get_children():
		if ch is Node3D:
			var p: Vector3 = (ch as Node3D).position
			if p.x >= x0 and p.x <= x1 and p.z >= z0 and p.z <= z1:
				# Never delete named sibling stations/sub-containers
				if String(ch.name).begins_with("H1_") or String(ch.name).begins_with("H2_") or String(ch.name).begins_with("H3_"):
					continue
				to_remove.append(ch)
	for n in to_remove:
		parent.remove_child(n)
		n.queue_free()

func _upgrade_h2_basement_hero_glbs(basement_root: Node3D) -> void:
	## Wave 2C: Mount Keiko, Tessa & Kwame basement hero bench GLBs strictly inside H2_PLAYER (not Block 2!).
	var ftop := BASEMENT_Y + FLOOR_T * 0.5
	var b1 := basement_root.find_child("H2_LabB01_Keiko", true, false) as Node3D
	if b1 != null:
		_prune_children_in_xz_rect(b1, -10.05, -6.55, -5.10, -4.15)
		var keiko_glb := _mount_lab_hero_glb(
			b1, "H2_KeikoSynbioBench_GLB", LAB_GLB_H2_KEIKO_BENCH,
			Vector3(-8.36, ftop, -4.64), 0.0, Vector3(1.85, 1.85, 0.82)
		)
		if keiko_glb != null:
			var bio_glow := OmniLight3D.new()
			bio_glow.name = "KeikoBioreactorAccentLight"
			bio_glow.shadow_enabled = false
			bio_glow.light_color = Color(0.28, 0.96, 0.56)
			bio_glow.light_energy = 0.25
			bio_glow.omni_range = 2.4
			bio_glow.distance_fade_enabled = true
			bio_glow.distance_fade_begin = 14.0
			bio_glow.distance_fade_length = 4.0
			bio_glow.position = Vector3(-8.55, ftop + 1.28, -4.12)
			b1.add_child(bio_glow)

	var b2 := basement_root.find_child("H2_LabB02_Tessa", true, false) as Node3D
	if b2 != null:
		_prune_children_in_xz_rect(b2, -4.55, -1.05, -5.10, -4.15)
		_mount_lab_hero_glb(
			b2, "H2_TessaIcpAssayBench_GLB", LAB_GLB_H2_TESSA_BENCH,
			Vector3(-2.79, ftop, -4.64), 0.0, Vector3(1.85, 1.72, 0.82)
		)

	var n1 := basement_root.find_child("H2_LabN01_Kwame", true, false) as Node3D
	if n1 != null:
		_prune_children_in_xz_rect(n1, -6.05, -2.95, 4.35, 5.50)
		_mount_lab_hero_glb(
			n1, "H2_KwamePetrologyBench_GLB", LAB_GLB_H2_KWAME_BENCH,
			Vector3(-4.55, ftop, 5.02), PI, Vector3(1.85, 1.68, 0.82)
		)

func _upgrade_h3_basement_hero_glbs(basement_root: Node3D) -> void:
	## Wave 2C: Mount Mei's 1,350 C Basalt Kiln & Pottery Station hero GLBs strictly inside H3 (not Block 2!).
	var ftop := BASEMENT_Y + FLOOR_T * 0.5
	var m34 := basement_root.find_child("H3_LabB34_Mei", true, false) as Node3D
	if m34 == null:
		return
	var kiln_node := m34.find_child("H3_Mei_KilnGlycolJacket", true, false) as Node3D
	var spin_node := m34.find_child("H3_Mei_WoolSpinner", true, false) as Node3D
	if kiln_node != null:
		_clear_children(kiln_node)
		if spin_node != null:
			_clear_children(spin_node)
		var kiln_glb := _mount_lab_hero_glb(
			kiln_node, "H3_MeiBasaltKiln_GLB", LAB_GLB_H3_MEI_KILN,
			Vector3(2.65, ftop, -4.26), 0.0, Vector3(2.20, 2.05, 1.55)
		)
		if kiln_glb != null:
			var kiln_glow := OmniLight3D.new()
			kiln_glow.name = "MeiKilnViewportAccentLight"
			kiln_glow.shadow_enabled = false
			kiln_glow.light_color = Color(1.0, 0.50, 0.16)
			kiln_glow.light_energy = 0.25
			kiln_glow.omni_range = 2.4
			kiln_glow.distance_fade_enabled = true
			kiln_glow.distance_fade_begin = 14.0
			kiln_glow.distance_fade_length = 4.0
			kiln_glow.position = Vector3(2.20, ftop + 1.15, -3.32)
			kiln_node.add_child(kiln_glow)

	_prune_children_in_xz_rect(m34, 7.30, 10.10, -5.10, -4.05)
	_mount_lab_hero_glb(
		m34, "H3_MeiPotteryStation_GLB", LAB_GLB_H3_MEI_POTTERY,
		Vector3(8.55, ftop, -4.58), 0.0, Vector3(1.94, 1.65, 0.89)
	)

func _format_usd_int(amount: float) -> String:
	var n: int = int(round(amount))
	var neg: bool = n < 0
	var s: String = str(abs(n))
	var out: String = ""
	var cnt: int = 0
	for i in range(s.length() - 1, -1, -1):
		if cnt > 0 and cnt % 3 == 0:
			out = "," + out
		out = s[i] + out
		cnt += 1
	return ("-$" if neg else "$") + out

func _resolve_martian_economy() -> Object:
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr) and "sim" in _hydro_mgr:
		var sim_v: Variant = _hydro_mgr.get("sim")
		if sim_v != null and "economy" in sim_v:
			return sim_v.get("economy") as Object
	var found := get_node_or_null("HydroLabManager")
	if found != null and "sim" in found:
		var sim_v2: Variant = found.get("sim")
		if sim_v2 != null and "economy" in sim_v2:
			return sim_v2.get("economy") as Object
	return null

func _bind_h2_produce_whiteboard_economy() -> void:
	if _h2_econ_bound:
		refresh_h2_produce_whiteboard()
		return
	var econ := _resolve_martian_economy()
	if econ != null and econ.has_signal("economy_changed"):
		if not econ.is_connected("economy_changed", Callable(self, "refresh_h2_produce_whiteboard")):
			econ.connect("economy_changed", Callable(self, "refresh_h2_produce_whiteboard"))
		_h2_econ_bound = true
	refresh_h2_produce_whiteboard()

func refresh_h2_produce_whiteboard() -> void:
	if _h2_produce_whiteboard_lbl == null or not is_instance_valid(_h2_produce_whiteboard_lbl):
		return
	var p_let := 8500.0
	var p_tom := 18000.0
	var p_pot := 11000.0
	var s_let := 0.0
	var s_tom := 0.0
	var s_pot := 0.0
	var econ := _resolve_martian_economy()
	if econ != null:
		var cp: Variant = econ.get("crop_prices")
		if cp is Dictionary:
			p_let = float((cp as Dictionary).get("lettuce", p_let))
			p_tom = float((cp as Dictionary).get("tomato", p_tom))
			p_pot = float((cp as Dictionary).get("potato", p_pot))
		var inv: Variant = econ.get("inventory")
		if inv is Dictionary:
			var d_inv := inv as Dictionary
			if d_inv.get("lettuce") is Dictionary:
				s_let = float((d_inv["lettuce"] as Dictionary).get("A", 0.0))
			if d_inv.get("tomato") is Dictionary:
				s_tom = float((d_inv["tomato"] as Dictionary).get("A", 0.0))
			if d_inv.get("potato") is Dictionary:
				s_pot = float((d_inv["potato"] as Dictionary).get("A", 0.0))
	_h2_produce_whiteboard_lbl.text = (
		"HAB 2 FRESH PRODUCE — TODAY'S PRICES\n"
		+ "────────────────────────────────────────\n"
		+ "Butterhead Lettuce   %s/kg   Gr.A: %.2f kg\n" % [_format_usd_int(p_let), s_let]
		+ "Red Robin Tomatoes   %s/kg   Gr.A: %.2f kg\n" % [_format_usd_int(p_tom), s_tom]
		+ "Norland Potatoes     %s/kg   Gr.A: %.2f kg" % [_format_usd_int(p_pot), s_pot]
	)

func _build_h2_living_fitout(root: Node3D, ftop: float) -> void:
	## Hab 2 Living Room (D-034 — Wet-Lab Community Kitchen: Keiko, Tessa, Kwame, Player):
	## 1. LIVE Magnetic Dry-Erase Produce Price Whiteboard (wired to MartianEconomy + $200,000 coffee joke!)
	## 2. Tessa's Nordic Coffee & Sourdough Counter Corner
	## 3. Keiko's Illuminated Bryum Moss & Showcase Herb Credenza (GLB hook + fallback)
	## 4. Kwame's Arcadia Stratigraphy & Mars Core Display Shelf
	## 5. Warm Reading Nook Accent Chair & Floor Lamp
	var fit := Node3D.new()
	fit.name = "H2_LivingFitout"
	root.add_child(fit)

	var steel_m := _pbr_mat("brushed_steel", Color(0.72, 0.75, 0.78))
	var steel_dk_m := _pbr_mat("brushed_steel", Color(0.32, 0.35, 0.39))
	var wood_m := _pbr_mat("wood", Color(0.50, 0.38, 0.27))
	var bezel_m := _pbr_mat("powdercoat", Color(0.16, 0.17, 0.20))
	var ceramic_wht_m := _pbr_mat("ceramic", Color(0.94, 0.93, 0.90))
	var linen_m := _pbr_mat("linen", Color(0.66, 0.59, 0.49))

	# --- 1. LIVE MAGNETIC DRY-ERASE PRODUCE PRICE WHITEBOARD (SHELL_N beside fridge, facing South -Z into dining!) ---
	# Positioned at (9.05, ftop + 1.56, 5.45) — cleanly right beside the upright fridge (x=10.24..10.96, z=4.41..5.15)
	# with zero overlap against overhead galley cabinets or dining chairs!
	var wb_root := Node3D.new()
	wb_root.name = "H2_ProduceWhiteboard"
	wb_root.position = Vector3(9.05, ftop + 1.56, 5.45)
	fit.add_child(wb_root)

	var wb_surf_m := StandardMaterial3D.new()
	wb_surf_m.albedo_color = Color(0.96, 0.97, 0.98)
	wb_surf_m.roughness = 0.20
	wb_surf_m.metallic = 0.02
	wb_surf_m.metallic_specular = 0.45
	# Brushed aluminum frame + glossy ceramic-white dry-erase board face
	_prop_pbr_box(Vector3(1.54, 0.92, 0.028), steel_m, Vector3(0.0, 0.0, 0.0), wb_root, false, true)
	var wb_face := MeshInstance3D.new()
	var wb_box := BoxMesh.new()
	wb_box.size = Vector3(1.46, 0.84, 0.010)
	wb_face.mesh = wb_box
	wb_face.material_override = wb_surf_m
	wb_face.position = Vector3(0.0, 0.0, -0.015)
	wb_face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wb_root.add_child(wb_face)
	# Bottom aluminum marker tray holding red, blue & black dry-erase markers + felt eraser
	_prop_pbr_box(Vector3(1.36, 0.020, 0.068), steel_m, Vector3(0.0, -0.46, -0.042), wb_root, false, false)
	_prop_pbr_box(Vector3(1.36, 0.024, 0.010), steel_m, Vector3(0.0, -0.450, -0.074), wb_root, false, false)
	var marker_defs := [
		[-0.38, Color(0.78, 0.14, 0.14)], # red dry-erase marker
		[-0.20, Color(0.14, 0.34, 0.78)], # blue dry-erase marker
		[-0.02, Color(0.14, 0.15, 0.17)], # black dry-erase marker
	]
	for mk: Array in marker_defs:
		var mx: float = float(mk[0])
		var mcol: Color = mk[1]
		_prop_cyl(0.0085, 0.0085, 0.11, ceramic_wht_m, Vector3(mx, -0.440, -0.044), wb_root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
		_prop_cyl(0.0092, 0.0092, 0.032, _pbr_mat("powdercoat", mcol), Vector3(mx + 0.062, -0.440, -0.044), wb_root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	# Felt dry-erase board eraser (dark charcoal felt + anodized grip)
	_prop_pbr_box(Vector3(0.13, 0.032, 0.046), bezel_m, Vector3(0.32, -0.432, -0.044), wb_root, false, false)
	_prop_pbr_box(Vector3(0.125, 0.014, 0.044), _pbr_mat("linen", Color(0.24, 0.25, 0.28)), Vector3(0.32, -0.446, -0.044), wb_root, false, false)
	# 4 colored magnetic whiteboard pucks at the corners
	for mag: Array in [
		[Vector3(-0.67, 0.36, -0.024), Color(0.22, 0.62, 0.36)],
		[Vector3(0.67, 0.36, -0.024), Color(0.84, 0.22, 0.18)],
		[Vector3(-0.67, -0.36, -0.024), Color(0.20, 0.44, 0.80)],
		[Vector3(0.67, -0.36, -0.024), Color(0.90, 0.64, 0.14)],
	]:
		_prop_cyl(0.016, 0.016, 0.008, _pbr_mat("powdercoat", mag[1]), mag[0], wb_root, Vector3(PI * 0.5, 0.0, 0.0), false, 12)

	var wb_lbl := Label3D.new()
	wb_lbl.name = "H2_ProduceWhiteboardLabel"
	wb_lbl.add_to_group("h2_produce_whiteboard")
	wb_lbl.font_size = 36
	wb_lbl.pixel_size = 0.00145
	wb_lbl.modulate = Color(0.10, 0.18, 0.34)
	wb_lbl.outline_size = 0
	wb_lbl.position = Vector3(0.0, 0.10, -0.025)
	wb_lbl.rotation = Vector3(0.0, PI, 0.0)
	wb_root.add_child(wb_lbl)
	_h2_produce_whiteboard_lbl = wb_lbl
	refresh_h2_produce_whiteboard()

	var coffee_lbl := Label3D.new()
	coffee_lbl.name = "H2_WhiteboardCoffeeJoke"
	coffee_lbl.add_to_group("h2_produce_whiteboard_joke")
	coffee_lbl.text = "1 CUP EARTH COFFEE .... $200,000  (NO CREDIT — TESSA)"
	coffee_lbl.font_size = 32
	coffee_lbl.pixel_size = 0.00135
	coffee_lbl.modulate = Color(0.76, 0.10, 0.10)
	coffee_lbl.outline_size = 0
	coffee_lbl.position = Vector3(0.02, -0.29, -0.026)
	coffee_lbl.rotation = Vector3(0.0, PI, 0.018)
	wb_root.add_child(coffee_lbl)

	# --- 2. TESSA'S NORDIC COFFEE & SOURDOUGH COUNTER CORNER (10.60, ftop + 0.90, +2.12) ---
	var cof_root := Node3D.new()
	cof_root.name = "H2_TessaCoffeeCorner"
	fit.add_child(cof_root)
	var cy := ftop + 0.90
	var copper_m := StandardMaterial3D.new()
	copper_m.albedo_color = Color(0.80, 0.44, 0.28)
	copper_m.metallic = 0.88
	copper_m.roughness = 0.24
	var clear_glass_m := StandardMaterial3D.new()
	clear_glass_m.albedo_color = Color(0.86, 0.93, 0.96, 0.36)
	clear_glass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	clear_glass_m.roughness = 0.08
	# Compact walnut cutting board
	_prop_pbr_box(Vector3(0.28, 0.022, 0.22), wood_m, Vector3(10.56, cy + 0.011, 2.08), cof_root, false, false, Vector3(0.0, 0.05, 0.0))
	# Copper gooseneck pour-over kettle (10.74, cy, 2.20)
	_prop_cyl(0.056, 0.068, 0.135, copper_m, Vector3(10.74, cy + 0.072, 2.20), cof_root, Vector3.ZERO, false, 16)
	_prop_cyl(0.014, 0.014, 0.022, bezel_m, Vector3(10.74, cy + 0.150, 2.20), cof_root, Vector3.ZERO, false, 10)
	_prop_cyl(0.007, 0.009, 0.125, copper_m, Vector3(10.66, cy + 0.088, 2.20), cof_root, Vector3(0.0, 0.0, 0.56), false, 10)
	_prop_pbr_box(Vector3(0.016, 0.09, 0.022), bezel_m, Vector3(10.82, cy + 0.078, 2.20), cof_root, false, false)
	# Hero Ceramic V60 Pour-Over Dripper + Borosilicate Glass Carafe (flush at y = cy, CarafeGlass shadow OFF!)
	var v60 := _mount_drinkware_glb(cof_root, DRINK_GLB_V60_CARAFE, Vector3(10.48, cy, 2.24), -PI * 0.5, true)
	if v60 == null:
		_prop_cyl(0.056, 0.018, 0.082, ceramic_wht_m, Vector3(10.48, cy + 0.156, 2.24), cof_root, Vector3.ZERO, false, 16)
	# Borosilicate glass tumbler beside Tessa's coffee corner on H2 galley counter
	_mount_drinkware_glb(cof_root, DRINK_GLB_GLASS_TUMBLER, Vector3(10.52, cy, 3.22), 0.0, true)
	# Clear glass jar of bubbly cream "SOL 1 MOTHER" sourdough starter (10.80, cy, 2.02)
	var starter_m := _pbr_mat("ceramic", Color(0.92, 0.87, 0.74))
	_prop_cyl(0.044, 0.044, 0.095, starter_m, Vector3(10.80, cy + 0.052, 2.02), cof_root, Vector3.ZERO, false, 14)
	var jar_mi := MeshInstance3D.new()
	var jar_cyl := CylinderMesh.new()
	jar_cyl.top_radius = 0.050
	jar_cyl.bottom_radius = 0.050
	jar_cyl.height = 0.145
	jar_mi.mesh = jar_cyl
	jar_mi.material_override = clear_glass_m
	jar_mi.position = Vector3(10.80, cy + 0.073, 2.02)
	jar_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cof_root.add_child(jar_mi)
	_prop_cyl(0.048, 0.048, 0.018, steel_m, Vector3(10.80, cy + 0.152, 2.02), cof_root, Vector3.ZERO, false, 14)
	var mother_lbl := Label3D.new()
	mother_lbl.name = "H2_SourdoughMotherLabel"
	mother_lbl.text = "SOL 1 MOTHER"
	mother_lbl.font_size = 24
	mother_lbl.pixel_size = 0.0009
	mother_lbl.modulate = Color(0.18, 0.14, 0.10)
	mother_lbl.position = Vector3(10.745, cy + 0.088, 2.02)
	mother_lbl.rotation = Vector3(0.0, -PI * 0.5, 0.0)
	cof_root.add_child(mother_lbl)

	# --- 3. KEIKO'S ILLUMINATED BRYUM MOSS & SHOWCASE HERB CREDENZA (-9.20, ftop, +0.76) ---
	var keiko_root := Node3D.new()
	keiko_root.name = "H2_KeikoMossCredenza"
	fit.add_child(keiko_root)
	# Solid credenza collider (always active whether GLB or procedural fallback renders!)
	var kc_body := StaticBody3D.new()
	kc_body.name = "KeikoCredenzaCollider"
	var kc_col := CollisionShape3D.new()
	var kc_box := BoxShape3D.new()
	kc_box.size = Vector3(1.60, 0.78, 0.48)
	kc_col.shape = kc_box
	kc_col.position = Vector3(-9.20, ftop + 0.39, 0.76)
	kc_body.add_child(kc_col)
	keiko_root.add_child(kc_body)

	var keiko_glb := _try_mount_living_glb(keiko_root, "KeikoMossCredenza_GLB", LIVING_GLB_H2_MOSS_CREDENZA, Vector3(-9.20, ftop, 0.76), 0.0)
	if keiko_glb == null:
		# Clean procedural fallback matching 1.60 x 0.48 m credenza + glowing glass moss terrarium + herb pots
		var moss_m := _pbr_mat("linen", Color(0.24, 0.52, 0.20))
		var herb_m := _pbr_mat("linen", Color(0.32, 0.62, 0.24))
		var pot_m := _pbr_mat("ceramic", Color(0.72, 0.40, 0.26))
		_prop_pbr_box(Vector3(1.58, 0.60, 0.46), wood_m, Vector3(-9.20, ftop + 0.46, 0.76), keiko_root, false, true)
		_prop_pbr_box(Vector3(1.62, 0.036, 0.48), steel_dk_m, Vector3(-9.20, ftop + 0.77, 0.76), keiko_root, false, false)
		for lx: float in [-9.92, -8.48]:
			for lz: float in [0.58, 0.94]:
				_prop_cyl(0.018, 0.022, 0.16, steel_dk_m, Vector3(lx, ftop + 0.08, lz), keiko_root, Vector3.ZERO, false, 10)
		# Sealed glass terrarium housing lush Bryum moss mounds (-9.46)
		_prop_pbr_box(Vector3(0.78, 0.036, 0.36), bezel_m, Vector3(-9.46, ftop + 0.805, 0.76), keiko_root, false, false)
		var moss_mesh := _mesh_superellipsoid(Vector3(0.30, 0.12, 0.22), 0.75, 0.68, false, 12, 8)
		_prop_mesh(moss_mesh, moss_m, Vector3(-9.60, ftop + 0.86, 0.76), keiko_root, Vector3.ZERO, false)
		_prop_mesh(moss_mesh, herb_m, Vector3(-9.32, ftop + 0.87, 0.77), keiko_root, Vector3(0.0, 0.4, 0.0), false)
		var tg_mi := MeshInstance3D.new()
		var tg_bm := BoxMesh.new()
		tg_bm.size = Vector3(0.76, 0.34, 0.34)
		tg_mi.mesh = tg_bm
		tg_mi.material_override = clear_glass_m
		tg_mi.position = Vector3(-9.46, ftop + 0.99, 0.76)
		tg_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		keiko_root.add_child(tg_mi)
		# Slim overhead 3000K LED bar arch
		_prop_pbr_box(Vector3(1.36, 0.026, 0.055), steel_m, Vector3(-9.20, ftop + 1.28, 0.76), keiko_root, false, false)
		_emissive_box(Vector3(1.26, 0.010, 0.032), Color(1.0, 0.94, 0.80), Color(1.0, 0.92, 0.74), 1.6, Vector3(-9.20, ftop + 1.264, 0.76), keiko_root)
		for sx: float in [-9.86, -8.54]:
			_prop_cyl(0.011, 0.011, 0.50, steel_m, Vector3(sx, ftop + 1.03, 0.76), keiko_root, Vector3.ZERO, false, 8)
		# Two showcase dwarf-basil / butterhead herb pots (-8.82, -8.58)
		for px: float in [-8.84, -8.58]:
			_prop_cyl(0.072, 0.056, 0.13, pot_m, Vector3(px, ftop + 0.855, 0.76), keiko_root, Vector3.ZERO, false, 14)
			var tuft := _mesh_superellipsoid(Vector3(0.16, 0.11, 0.16), 0.78, 0.72, false, 10, 8)
			_prop_mesh(tuft, herb_m, Vector3(px, ftop + 0.96, 0.76), keiko_root, Vector3.ZERO, false)
	# Warm non-shadow terrarium glow (zero shadow-atlas cost!)
	var moss_light := OmniLight3D.new()
	moss_light.name = "KeikoMossAccentLight"
	moss_light.shadow_enabled = false
	moss_light.light_color = Color(1.0, 0.92, 0.76)
	moss_light.light_energy = 0.22
	moss_light.omni_range = 2.0
	moss_light.position = Vector3(-9.20, ftop + 1.18, 0.78)
	keiko_root.add_child(moss_light)

	# --- 4. KWAME'S ARCADIA STRATIGRAPHY & MARS CORE DISPLAY SHELF (-6.20, ftop + 1.35, +0.48) ---
	var kw_root := Node3D.new()
	kw_root.name = "H2_KwameCoreShelf"
	fit.add_child(kw_root)
	var kw_x := -6.20
	var kw_y := ftop + 1.35
	_prop_pbr_box(Vector3(1.18, 0.028, 0.22), steel_m, Vector3(kw_x, kw_y, 0.57), kw_root, false, true)
	for brx: float in [kw_x - 0.46, kw_x + 0.46]:
		_prop_pbr_box(Vector3(0.022, 0.11, 0.18), steel_dk_m, Vector3(brx, kw_y - 0.06, 0.55), kw_root, false, false)
	# 5 distinct Arcadia basalt, scoria, evaporite & banded core specimens + tiny white geologic tags
	var core_defs := [
		[-0.44, 0.032, 0.115, Color(0.22, 0.22, 0.25), "ARC-01"],
		[-0.22, 0.036, 0.092, Color(0.54, 0.28, 0.20), "ARC-02"],
		[0.00, 0.030, 0.130, Color(0.76, 0.70, 0.62), "ARC-03"],
		[0.22, 0.035, 0.105, Color(0.46, 0.36, 0.28), "ARC-04"],
		[0.44, 0.031, 0.120, Color(0.26, 0.30, 0.26), "ARC-05"],
	]
	for cd: Array in core_defs:
		var cx: float = kw_x + float(cd[0])
		var cr: float = float(cd[1])
		var ch_c: float = float(cd[2])
		var cm := _pbr_mat("concrete", cd[3])
		_prop_cyl(cr, cr * 1.05, ch_c, cm, Vector3(cx, kw_y + 0.014 + ch_c * 0.5, 0.56), kw_root, Vector3(0.0, float(cd[0]) * 2.0, 0.06), false, 10)
		_prop_pbr_box(Vector3(0.085, 0.026, 0.006), ceramic_wht_m, Vector3(cx, kw_y + 0.024, 0.655), kw_root, false, false, Vector3(-0.35, 0.0, 0.0))
	# Framed polarized thin-section micrograph print mounted cleanly above Kwame's core shelf
	var ts_y := ftop + 1.82
	_prop_pbr_box(Vector3(0.58, 0.38, 0.028), bezel_m, Vector3(kw_x, ts_y, 0.48), kw_root, false, true)
	_prop_pbr_box(Vector3(0.50, 0.30, 0.012), _pbr_mat("ceramic", Color(0.14, 0.16, 0.26)), Vector3(kw_x, ts_y, 0.494), kw_root, false, false)
	for bi in range(4):
		var bcols := [Color(0.86, 0.62, 0.22), Color(0.32, 0.66, 0.82), Color(0.76, 0.30, 0.44), Color(0.42, 0.78, 0.54)]
		_prop_pbr_box(Vector3(0.11, 0.18, 0.006), _pbr_mat("ceramic", bcols[bi]), Vector3(kw_x - 0.16 + float(bi) * 0.105, ts_y + ((bi % 2) * 0.04 - 0.02), 0.501), kw_root, false, false, Vector3(0.0, 0.0, 0.22 * float(bi) - 0.30))

	# --- 5. WARM READING NOOK ACCENT CHAIR & FLOOR LAMP (-10.22, ftop, +1.58, angled NE 38 deg) ---
	var rn_root := Node3D.new()
	rn_root.name = "H2_ReadingNook"
	fit.add_child(rn_root)
	var ch_pos := Vector3(-10.22, ftop, 1.58)
	var ch_yaw := deg_to_rad(38.0)
	var ch_node := Node3D.new()
	ch_node.position = ch_pos
	ch_node.rotation = Vector3(0.0, ch_yaw, 0.0)
	rn_root.add_child(ch_node)
	var rc_seat := _mesh_superellipsoid(Vector3(0.58, 0.12, 0.56), 0.48, 0.40, false, 14, 8)
	var rc_back := _mesh_superellipsoid(Vector3(0.56, 0.44, 0.12), 0.50, 0.42, false, 14, 8)
	_prop_mesh(rc_seat, linen_m, Vector3(0.0, 0.42, 0.0), ch_node, Vector3.ZERO, false)
	_prop_mesh(rc_back, linen_m, Vector3(0.0, 0.70, -0.24), ch_node, Vector3(0.16, 0.0, 0.0), false)
	for sx: float in [-0.24, 0.24]:
		for sz: float in [-0.22, 0.22]:
			_prop_cyl(0.015, 0.019, 0.38, steel_m, Vector3(sx, 0.19, sz), ch_node, Vector3.ZERO, false, 10)
		_prop_pbr_box(Vector3(0.045, 0.036, 0.50), wood_m, Vector3(sx * 1.15, 0.58, -0.02), ch_node, false, false)
	# Sleek matte-black & warm-brass floor lamp tucked cleanly in SW corner behind chair (-10.72, +1.05)
	var brass_m := StandardMaterial3D.new()
	brass_m.albedo_color = Color(0.82, 0.68, 0.36)
	brass_m.metallic = 0.85
	brass_m.roughness = 0.28
	var lx_p := -10.72
	var lz_p := 1.05
	_prop_cyl(0.14, 0.15, 0.026, bezel_m, Vector3(lx_p, ftop + 0.013, lz_p), rn_root, Vector3.ZERO, false, 16)
	_prop_cyl(0.012, 0.014, 1.48, bezel_m, Vector3(lx_p, ftop + 0.76, lz_p), rn_root, Vector3.ZERO, false, 10)
	_prop_cyl(0.016, 0.016, 0.12, brass_m, Vector3(lx_p, ftop + 1.48, lz_p), rn_root, Vector3.ZERO, false, 10)
	var shade_em := _emissive_mat(Color(0.96, 0.88, 0.74), Color(1.0, 0.86, 0.64), 0.75)
	_prop_cyl(0.13, 0.19, 0.24, shade_em, Vector3(lx_p, ftop + 1.62, lz_p), rn_root, Vector3.ZERO, false, 18)
	var lamp_light := OmniLight3D.new()
	lamp_light.name = "H2ReadingLampLight"
	lamp_light.shadow_enabled = false
	lamp_light.light_color = Color(1.0, 0.86, 0.66)
	lamp_light.light_energy = 0.24
	lamp_light.omni_range = 2.4
	lamp_light.position = Vector3(lx_p + 0.08, ftop + 1.56, lz_p + 0.08)
	rn_root.add_child(lamp_light)

func _build_h3_living_fitout(root: Node3D, ftop: float) -> void:
	## Hab 3 Living Room (D-034 — Game Night, Cinema & Ceramics Hub: Elena, Lukas, Mei, Ollie):
	## 1. Elena's 4-Seat Euro Board-Game Table (-8.40, ftop, +1.28; GLB hook + fallback)
	## 2. Crew Polaroid & Game-Night Leaderboard Corkboard on B2_N (-8.40, +1.55, +0.48)
	## 3. Ollie's Retro Media Console & Hi-Fi Speaker Stack + ARCADIA-NAS on SHELL_W (-10.76, +3.45)
	## 4. Mei's Fired Martian Basalt-Ceramic Display Shelf on B2_N (-5.55, +1.18, +0.48; GLB hook + fallback)
	## 5. 2x2 Framed Mars Astrophotography Gallery + Lukas's SHARAD Glacier Panorama on SHELL_N
	var fit := Node3D.new()
	fit.name = "H3_LivingFitout"
	root.add_child(fit)

	var steel_m := _pbr_mat("brushed_steel", Color(0.68, 0.71, 0.75))
	var steel_dk_m := _pbr_mat("brushed_steel", Color(0.28, 0.30, 0.34))
	var wood_m := _pbr_mat("wood", Color(0.54, 0.41, 0.29))
	var bezel_m := _pbr_mat("powdercoat", Color(0.14, 0.15, 0.18))
	var felt_m := _pbr_mat("linen", Color(0.32, 0.42, 0.48))
	var ceramic_wht_m := _pbr_mat("ceramic", Color(0.94, 0.93, 0.90))

	# --- 1. ELENA'S 4-SEAT EURO BOARD-GAME TABLE (-5.35, ftop, +3.90; behind couch, clear of airlock path!) ---
	var gt_root := Node3D.new()
	gt_root.name = "H3_ElenaGameTable"
	fit.add_child(gt_root)
	# Compact tabletop collider (0.96 x 0.76 x 0.78 m) keeping >= 1.0 m walkway behind couch & clear of airlock
	var gt_body := StaticBody3D.new()
	gt_body.name = "ElenaGameTableCollider"
	var gt_col := CollisionShape3D.new()
	var gt_box := BoxShape3D.new()
	gt_box.size = Vector3(0.96, 0.76, 0.78)
	gt_col.shape = gt_box
	gt_col.position = Vector3(-5.35, ftop + 0.38, 3.90)
	gt_body.add_child(gt_col)
	gt_root.add_child(gt_body)

	var gt_glb := _try_mount_living_glb(gt_root, "ElenaGameTable_GLB", LIVING_GLB_H3_GAME_TABLE, Vector3(-5.35, ftop, 3.90), 0.0)
	if gt_glb == null:
		# Clean procedural fallback: honeycomb-walnut tabletop + 4 tucked bent-Al/felt chairs + Euro hex board game
		var tx := -5.35
		var tz := 3.90
		var th := 0.74
		_prop_pbr_box(Vector3(0.96, 0.040, 0.78), wood_m, Vector3(tx, ftop + th, tz), gt_root, false, true)
		for lx: float in [tx - 0.42, tx + 0.42]:
			for lz: float in [tz - 0.33, tz + 0.33]:
				_prop_cyl(0.016, 0.022, th - 0.02, steel_dk_m, Vector3(lx, ftop + (th - 0.02) * 0.5, lz), gt_root, Vector3.ZERO, false, 10)
		# 4 tucked chairs strictly inside Z in [0.58..1.98]
		var g_seat := _mesh_superellipsoid(Vector3(0.40, 0.048, 0.38), 0.44, 0.36, false, 12, 8)
		var g_back := _mesh_superellipsoid(Vector3(0.38, 0.28, 0.042), 0.44, 0.36, false, 12, 8)
		var g_chairs := [
			[Vector3(tx - 0.24, ftop, tz - 0.46), 0.0],
			[Vector3(tx + 0.24, ftop, tz - 0.46), 0.0],
			[Vector3(tx - 0.24, ftop, tz + 0.46), PI],
			[Vector3(tx + 0.24, ftop, tz + 0.46), PI],
		]
		for ch_d: Array in g_chairs:
			var cp: Vector3 = ch_d[0]
			var cyaw: float = float(ch_d[1])
			var fwd := Vector3(sin(cyaw), 0.0, cos(cyaw))
			_prop_mesh(g_seat, felt_m, Vector3(cp.x, cp.y + 0.44, cp.z), gt_root, Vector3(0.0, cyaw, 0.0), false)
			_prop_mesh(g_back, felt_m, Vector3(cp.x, cp.y + 0.68, cp.z) - fwd * 0.17, gt_root, Vector3(0.0, cyaw, 0.0), false)
			for sx: float in [-0.16, 0.16]:
				for sz: float in [-0.15, 0.15]:
					_prop_cyl(0.011, 0.013, 0.43, steel_m, Vector3(cp.x + sx, cp.y + 0.215, cp.z + sz), gt_root, Vector3.ZERO, false, 8)
		# Colorful wooden hex-tile Euro board game + meeples on tabletop
		var hex_cols := [
			Color(0.36, 0.60, 0.28), Color(0.84, 0.68, 0.28), Color(0.70, 0.36, 0.22),
			Color(0.46, 0.50, 0.56), Color(0.30, 0.52, 0.72), Color(0.78, 0.54, 0.26), Color(0.28, 0.46, 0.26)
		]
		var hex_offsets := [
			Vector2(0.0, 0.0), Vector2(0.11, 0.0), Vector2(-0.11, 0.0),
			Vector2(0.055, 0.095), Vector2(-0.055, 0.095), Vector2(0.055, -0.095), Vector2(-0.055, -0.095)
		]
		for hi in range(hex_offsets.size()):
			var ho: Vector2 = hex_offsets[hi]
			_prop_cyl(0.056, 0.056, 0.010, _pbr_mat("wood", hex_cols[hi]), Vector3(tx + ho.x, ftop + th + 0.025, tz + ho.y), gt_root, Vector3.ZERO, false, 6)
		for mi in range(4):
			var mp_cols := [Color(0.84, 0.18, 0.18), Color(0.18, 0.44, 0.84), Color(0.92, 0.72, 0.16), Color(0.92, 0.92, 0.92)]
			_prop_cyl(0.011, 0.014, 0.028, _pbr_mat("powdercoat", mp_cols[mi]), Vector3(tx - 0.18 + float(mi) * 0.12, ftop + th + 0.036, tz + 0.22 * (1.0 if mi % 2 == 0 else -1.0)), gt_root, Vector3.ZERO, false, 8)

	# --- 2. CREW POLAROID & GAME-NIGHT LEADERBOARD CORKBOARD ON B2_N (-8.40, +1.55, +0.48) ---
	var cb_root := Node3D.new()
	cb_root.name = "H3_LeaderboardCorkboard"
	fit.add_child(cb_root)
	var cork_m := _pbr_mat("wood", Color(0.64, 0.48, 0.30))
	_prop_pbr_box(Vector3(1.46, 0.78, 0.030), steel_m, Vector3(-8.40, ftop + 1.55, 0.48), cb_root, false, true)
	_prop_pbr_box(Vector3(1.38, 0.70, 0.014), cork_m, Vector3(-8.40, ftop + 1.55, 0.494), cb_root, false, false)
	# 6 slightly tilted candid crew Polaroid instant prints on the left half
	var pol_defs := [
		[-8.94, 1.72, 0.07, Color(0.32, 0.56, 0.30)],
		[-8.72, 1.74, -0.05, Color(0.76, 0.42, 0.24)],
		[-8.50, 1.70, 0.04, Color(0.28, 0.44, 0.68)],
		[-8.92, 1.42, -0.06, Color(0.68, 0.34, 0.22)],
		[-8.70, 1.40, 0.08, Color(0.40, 0.52, 0.44)],
		[-8.48, 1.43, -0.03, Color(0.24, 0.34, 0.52)],
	]
	for pd: Array in pol_defs:
		var px: float = float(pd[0])
		var py: float = ftop + float(pd[1])
		var rz: float = float(pd[2])
		_prop_pbr_box(Vector3(0.15, 0.18, 0.005), ceramic_wht_m, Vector3(px, py, 0.504), cb_root, false, false, Vector3(0.0, 0.0, rz))
		_prop_pbr_box(Vector3(0.125, 0.125, 0.006), _pbr_mat("ceramic", pd[3]), Vector3(px, py + 0.014, 0.506), cb_root, false, false, Vector3(0.0, 0.0, rz))
		_prop_cyl(0.008, 0.008, 0.012, _pbr_mat("powdercoat", Color(0.84, 0.20, 0.16)), Vector3(px, py + 0.078, 0.510), cb_root, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
	# Hand-lettered Tabletop Leaderboard sheet on the right half
	_prop_pbr_box(Vector3(0.56, 0.58, 0.006), ceramic_wht_m, Vector3(-8.02, ftop + 1.55, 0.504), cb_root, false, false)
	var lb_lbl := Label3D.new()
	lb_lbl.name = "H3_LeaderboardLabel"
	lb_lbl.add_to_group("h3_leaderboard")
	lb_lbl.text = "ARCADIA TABLETOP\nLEADERBOARD\n────────────────\n1. ELENA   14 W\n2. KWAME   11 W\n3. OLLIE    9 W\n4. MEI      8 W\n5. LUKAS    6 W"
	lb_lbl.font_size = 28
	lb_lbl.pixel_size = 0.0012
	lb_lbl.modulate = Color(0.14, 0.16, 0.22)
	lb_lbl.position = Vector3(-8.02, ftop + 1.55, 0.510)
	cb_root.add_child(lb_lbl)

	# --- 3. OLLIE'S RETRO MEDIA CONSOLE & HI-FI SPEAKER STACK + ARCADIA-NAS (SHELL_W, x=-10.76, z=+3.45) ---
	var hifi_root := Node3D.new()
	hifi_root.name = "H3_OllieHiFiStack"
	fit.add_child(hifi_root)
	var console_top := ftop + 0.473
	var cloth_m := _pbr_mat("linen", Color(0.16, 0.17, 0.19))
	var cone_m := StandardMaterial3D.new()
	cone_m.albedo_color = Color(0.76, 0.46, 0.22)
	cone_m.metallic = 0.72
	cone_m.roughness = 0.30
	# Pair of compact anodized bookshelf Hi-Fi speakers flanking the TV
	for sz: float in [2.68, 4.22]:
		_prop_pbr_box(Vector3(0.22, 0.34, 0.22), bezel_m, Vector3(-10.74, console_top + 0.17, sz), hifi_root, false, true)
		_prop_pbr_box(Vector3(0.014, 0.30, 0.19), cloth_m, Vector3(-10.628, console_top + 0.17, sz), hifi_root, false, false)
		_prop_cyl(0.048, 0.048, 0.010, cone_m, Vector3(-10.620, console_top + 0.12, sz), hifi_root, Vector3(0.0, 0.0, PI * 0.5), false, 16)
		_prop_cyl(0.024, 0.024, 0.010, steel_m, Vector3(-10.620, console_top + 0.24, sz), hifi_root, Vector3(0.0, 0.0, PI * 0.5), false, 14)
	# Brushed-aluminum ARCADIA-NAS thin media client centered on console with blinking LEDs
	_prop_pbr_box(Vector3(0.26, 0.088, 0.42), steel_m, Vector3(-10.74, console_top + 0.044, 3.45), hifi_root, false, true)
	_prop_pbr_box(Vector3(0.012, 0.068, 0.38), bezel_m, Vector3(-10.608, console_top + 0.044, 3.45), hifi_root, false, false)
	_emissive_box(Vector3(0.008, 0.010, 0.016), Color(0.20, 0.90, 0.45), Color(0.20, 0.95, 0.45), 1.5, Vector3(-10.600, console_top + 0.056, 3.32), hifi_root)
	_emissive_box(Vector3(0.008, 0.010, 0.016), Color(0.95, 0.62, 0.14), Color(0.98, 0.66, 0.16), 1.4, Vector3(-10.600, console_top + 0.056, 3.36), hifi_root)
	var nas_lbl := Label3D.new()
	nas_lbl.name = "H3_ArcadiaNasLabel"
	nas_lbl.text = "ARCADIA-NAS · 8TB"
	nas_lbl.font_size = 20
	nas_lbl.pixel_size = 0.0009
	nas_lbl.modulate = Color(0.78, 0.90, 0.96)
	nas_lbl.position = Vector3(-10.598, console_top + 0.038, 3.50)
	nas_lbl.rotation = Vector3(0.0, PI * 0.5, 0.0)
	hifi_root.add_child(nas_lbl)

	# --- 4. MEI'S FIRED MARTIAN BASALT-CERAMIC DISPLAY SHELF (-6.12, +1.18, +0.48; clears SwitchPanel_COMMON_WEST!) ---
	var mei_root := Node3D.new()
	mei_root.name = "H3_MeiBasaltCeramics"
	fit.add_child(mei_root)
	var mei_glb := _try_mount_living_glb(mei_root, "MeiBasaltCeramics_GLB", LIVING_GLB_H3_CERAMICS, Vector3(-6.12, ftop + 1.18, 0.48), 0.0)
	if mei_glb == null:
		var mx := -6.12
		var my := ftop + 1.18
		var basalt_glaze_m := StandardMaterial3D.new()
		basalt_glaze_m.albedo_color = Color(0.18, 0.16, 0.18)
		basalt_glaze_m.metallic = 0.25
		basalt_glaze_m.roughness = 0.28
		var irid_vase_m := StandardMaterial3D.new()
		irid_vase_m.albedo_color = Color(0.24, 0.30, 0.34)
		irid_vase_m.metallic = 0.62
		irid_vase_m.roughness = 0.16
		var clay_m := _pbr_mat("ceramic", Color(0.46, 0.28, 0.22))
		_prop_pbr_box(Vector3(1.15, 0.030, 0.24), steel_dk_m, Vector3(mx, my, 0.58), mei_root, false, true)
		for brx: float in [mx - 0.44, mx + 0.44]:
			_prop_pbr_box(Vector3(0.024, 0.11, 0.18), steel_m, Vector3(brx, my - 0.06, 0.55), mei_root, false, false)
		# Hand-thrown basalt-ceramic bowls, espresso cups & iridescent basalt-glass vases
		var bowl_m_geo := _mesh_superellipsoid(Vector3(0.18, 0.085, 0.18), 0.72, 0.68, true, 14, 8)
		var bowl_sm_geo := _mesh_superellipsoid(Vector3(0.14, 0.072, 0.14), 0.72, 0.68, true, 14, 8)
		_prop_mesh(bowl_m_geo, basalt_glaze_m, Vector3(mx - 0.40, my + 0.060, 0.58), mei_root, Vector3.ZERO, false)
		_prop_mesh(bowl_sm_geo, clay_m, Vector3(mx - 0.18, my + 0.052, 0.58), mei_root, Vector3.ZERO, false)
		_prop_cyl(0.028, 0.024, 0.062, basalt_glaze_m, Vector3(mx + 0.02, my + 0.046, 0.59), mei_root, Vector3.ZERO, false, 12)
		_prop_cyl(0.028, 0.024, 0.062, clay_m, Vector3(mx + 0.11, my + 0.046, 0.57), mei_root, Vector3.ZERO, false, 12)
		_prop_cyl(0.034, 0.058, 0.22, irid_vase_m, Vector3(mx + 0.28, my + 0.125, 0.58), mei_root, Vector3.ZERO, false, 16)
		_prop_cyl(0.026, 0.044, 0.16, irid_vase_m, Vector3(mx + 0.43, my + 0.095, 0.58), mei_root, Vector3.ZERO, false, 16)

	# --- 5. 2x2 FRAMED MARS ASTROPHOTOGRAPHY GALLERY (-6.12, +1.84, +0.48) & LUKAS'S SHARAD GLACIER PANORAMA ---
	var gal_root := Node3D.new()
	gal_root.name = "H3_AstroAndSharadGallery"
	fit.add_child(gal_root)
	var astro_cols := [
		Color(0.24, 0.42, 0.64), # blue Martian sunset twilight
		Color(0.14, 0.20, 0.36), # Phobos starfield transit
		Color(0.62, 0.36, 0.22), # Arcadia dust-devil rim
		Color(0.20, 0.32, 0.50), # dusk crater horizon
	]
	for ai in range(4):
		var col_i: int = ai % 2
		var row_i: int = ai / 2
		var ax := -6.12 + (-0.21 if col_i == 0 else 0.21)
		var ay := ftop + (1.98 if row_i == 0 else 1.68)
		_prop_pbr_box(Vector3(0.36, 0.25, 0.024), bezel_m, Vector3(ax, ay, 0.48), gal_root, false, false)
		_prop_pbr_box(Vector3(0.30, 0.19, 0.010), _pbr_mat("ceramic", astro_cols[ai]), Vector3(ax, ay, 0.492), gal_root, false, false)
		# Crisp bright horizon / twilight sun disc accent
		_prop_pbr_box(Vector3(0.28, 0.036, 0.005), _pbr_mat("ceramic", Color(0.82, 0.88, 0.96) if ai == 0 else Color(0.76, 0.48, 0.30)), Vector3(ax, ay - 0.055, 0.498), gal_root, false, false)

	# Lukas's SHARAD Subsurface Arcadia Glacier Panorama centered on SHELL_N (-8.20, +1.68, +5.45 facing -Z)
	var sh_x := -8.20
	var sh_y := ftop + 1.68
	var sh_z := 5.45
	_prop_pbr_box(Vector3(1.88, 0.56, 0.030), bezel_m, Vector3(sh_x, sh_y, sh_z), gal_root, false, true)
	_prop_pbr_box(Vector3(1.78, 0.46, 0.012), _pbr_mat("ceramic", Color(0.08, 0.11, 0.16)), Vector3(sh_x, sh_y, sh_z - 0.015), gal_root, false, false)
	# Subsurface radargram strata bands (surface regolith ochre + crisp cyan-white ice sheet reflectors)
	_prop_pbr_box(Vector3(1.72, 0.045, 0.006), _pbr_mat("ceramic", Color(0.78, 0.46, 0.28)), Vector3(sh_x, sh_y + 0.14, sh_z - 0.022), gal_root, false, false)
	_prop_pbr_box(Vector3(1.72, 0.085, 0.006), _pbr_mat("ceramic", Color(0.34, 0.72, 0.92)), Vector3(sh_x, sh_y + 0.02, sh_z - 0.022), gal_root, false, false)
	_prop_pbr_box(Vector3(1.72, 0.030, 0.006), _pbr_mat("ceramic", Color(0.78, 0.94, 1.00)), Vector3(sh_x, sh_y - 0.06, sh_z - 0.022), gal_root, false, false)
	var sh_lbl := Label3D.new()
	sh_lbl.name = "H3_SharadGlacierLabel"
	sh_lbl.text = "SHARAD · ARCADIA PLANITIA SUBSURFACE ICE SHEET · 40–90 m DEPTH"
	sh_lbl.font_size = 24
	sh_lbl.pixel_size = 0.0013
	sh_lbl.modulate = Color(0.84, 0.94, 0.98)
	sh_lbl.position = Vector3(sh_x, sh_y - 0.17, sh_z - 0.026)
	sh_lbl.rotation = Vector3(0.0, PI, 0.0)
	gal_root.add_child(sh_lbl)

func _build_h1_teleop_rig(
	parent: Node3D,
	rig_name: String,
	cx: float,
	ftop: float,
	cz: float,
	primary_col: Color,
	accent_col: Color,
	rig_scale: float = 1.0
) -> void:
	## Curved triple-monitor + dual HOTAS heavy-equipment teleoperations station facing South (-Z).
	var rig := Node3D.new()
	rig.name = rig_name
	rig.position = Vector3(cx, ftop, cz)
	rig.scale = Vector3(rig_scale, 1.0, rig_scale)
	parent.add_child(rig)

	var frame_m := _pbr_mat("powdercoat", Color(0.20, 0.22, 0.26))
	var deck_m := _pbr_mat("powdercoat", Color(0.28, 0.31, 0.35))
	var bezel_m := _pbr_mat("powdercoat", Color(0.13, 0.14, 0.17))
	var steel_m := _pbr_mat("brushed_steel", Color(0.68, 0.71, 0.75))
	var leather_m := _pbr_mat("leather", Color(0.18, 0.19, 0.22))
	var hazard_m := _pbr_mat("powdercoat", Color(0.84, 0.56, 0.14))
	var estop_m := _pbr_mat("powdercoat", Color(0.82, 0.14, 0.12))

	var dh := 0.76
	# Curved wraparound operator console desk (facing South -Z: monitors at z = -0.36, operator chair at z = +0.60)
	_prop_pbr_box(Vector3(1.56, 0.048, 0.68), deck_m, Vector3(0.0, dh, -0.10), rig, true, true)
	for side: float in [-1.0, 1.0]:
		_prop_pbr_box(Vector3(0.68, 0.048, 0.56), deck_m, Vector3(side * 0.96, dh, 0.08), rig, true, true, Vector3(0.0, -side * 0.42, 0.0))
		# Heavy side pedestals + cable shroud
		_prop_pbr_box(Vector3(0.36, dh - 0.04, 0.58), frame_m, Vector3(side * 0.94, (dh - 0.04) * 0.5, -0.02), rig, true, true)
		_prop_pbr_box(Vector3(0.38, 0.045, 0.60), hazard_m, Vector3(side * 0.94, 0.024, -0.02), rig, false, false)
	# Under-desk dual excavator/crane foot pedal assembly
	_prop_pbr_box(Vector3(0.62, 0.032, 0.28), frame_m, Vector3(0.0, 0.016, -0.14), rig, false, false)
	for px: float in [-0.16, 0.16]:
		_prop_pbr_box(Vector3(0.11, 0.022, 0.22), steel_m, Vector3(px, 0.085, -0.14), rig, false, false, Vector3(0.36, 0.0, 0.0))

	# Curved triple-monitor telemetry array (screen faces North +Z toward operator!)
	var mon_y := dh + 0.37
	var mon_defs := [
		[Vector3(0.0, mon_y, -0.34), 0.0, primary_col],
		[Vector3(-0.74, mon_y, -0.22), 0.36, accent_col],
		[Vector3(0.74, mon_y, -0.22), -0.36, primary_col.lerp(accent_col, 0.5)],
	]
	for md: Array in mon_defs:
		var mp: Vector3 = md[0]
		var myaw: float = float(md[1])
		var mcol: Color = md[2]
		_prop_pbr_box(Vector3(0.70, 0.42, 0.034), bezel_m, mp, rig, false, true, Vector3(0.0, myaw, 0.0))
		var fwd := Vector3(sin(myaw), 0.0, cos(myaw)) # faces operator (+Z)
		_emissive_box(Vector3(0.65, 0.37, 0.008), mcol.darkened(0.42), mcol, 0.82, mp + fwd * 0.020, rig, myaw)
		_prop_cyl(0.022, 0.024, 0.30, steel_m, Vector3(mp.x, dh + 0.15, mp.z - 0.03), rig, Vector3.ZERO, false, 10)
		_prop_cyl(0.09, 0.10, 0.014, frame_m, Vector3(mp.x, dh + 0.032, mp.z - 0.03), rig, Vector3.ZERO, false, 12)

	# Ruggedized tactile keyboard + illuminated dual HOTAS sticks + red mushroom E-Stop button
	_prop_pbr_box(Vector3(0.44, 0.024, 0.16), bezel_m, Vector3(0.0, dh + 0.036, 0.08), rig, false, false)
	var stick_base := _mesh_superellipsoid(Vector3(0.16, 0.044, 0.18), 0.36, 0.30, false, 12, 8)
	var stick_head := _mesh_superellipsoid(Vector3(0.048, 0.056, 0.058), 0.65, 0.55, false, 10, 8)
	for sx: float in [-0.46, 0.46]:
		_prop_mesh(stick_base, frame_m, Vector3(sx, dh + 0.046, 0.14), rig, Vector3.ZERO, false)
		_prop_cyl(0.024, 0.038, 0.038, leather_m, Vector3(sx, dh + 0.076, 0.14), rig, Vector3.ZERO, false, 12)
		_prop_cyl(0.019, 0.016, 0.14, bezel_m, Vector3(sx, dh + 0.145, 0.14), rig, Vector3(-0.10, 0.0, 0.0), false, 12)
		_prop_mesh(stick_head, leather_m, Vector3(sx, dh + 0.210, 0.132), rig, Vector3(-0.10, 0.0, 0.0), false)
		_emissive_box(Vector3(0.06, 0.010, 0.012), accent_col, accent_col, 1.3, Vector3(sx, dh + 0.070, 0.225), rig)
	# Red E-Stop housing & mushroom cap on right wing
	_prop_pbr_box(Vector3(0.11, 0.055, 0.11), hazard_m, Vector3(0.86, dh + 0.052, 0.18), rig, false, false)
	_prop_cyl(0.036, 0.026, 0.038, estop_m, Vector3(0.86, dh + 0.095, 0.18), rig, Vector3.ZERO, false, 14)

	# Ergonomic operator swivel chair facing South (-Z) toward the monitors
	_build_task_chair(parent, Vector3(cx, ftop, cz + 0.62), PI)

func _build_h1_basement_fitout(parent: Node3D) -> void:
	## Hab 1 Rev 2.1 Basement Fitout (ZERO extra OmniLight3Ds; strictly clears doors, switches, stairs & columns):
	## 1. Merged B-03 + B-04 (x=0..11, z=-5.1..-0.8): NOC / SOC & Heavy-Equipment Teleops Command Bay
	##    with TeleopRig_1, TeleopRig_2, 3.6m live H1_NOC_StatusLabel wall, and survey drafting table.
	## 2. B-01 (x=-11..-5.575, z=-5.1..-0.8): Machine, Fabrication & Print-Nozzle Rebuild Shop.
	## 3. B-02 (x=-5.575..0, z=-5.1..-0.8): Outpost Utilities Lab (Water RO/CDRA + 500V DC HVDC Power).
	## 4. MED M-01 (x=-6.7..-2.4, z=0.8..5.5): Dr. Samira's Positive-Pressure ER / Trauma Bay.
	## 5. NE Solid-Slab Alcove (x=7.2..10.9, z=2.8..5.4): ISS Fold-Away Countermeasure Gym (H1-GYM-01).
	var fit := Node3D.new()
	fit.name = "H1_BasementFitout"
	parent.add_child(fit)

	var ftop := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m
	var steel_m := _pbr_mat("brushed_steel", Color(0.66, 0.69, 0.73))
	var steel_dk_m := _pbr_mat("brushed_steel", Color(0.30, 0.33, 0.37))
	var brass_m := _pbr_mat("brushed_brass", Color(0.76, 0.58, 0.24))
	var frame_m := _pbr_mat("powdercoat", Color(0.22, 0.25, 0.29))
	var cab_lt_m := _pbr_mat("powdercoat", Color(0.42, 0.45, 0.49))
	var bezel_m := _pbr_mat("powdercoat", Color(0.13, 0.14, 0.17))
	var hazard_m := _pbr_mat("powdercoat", Color(0.84, 0.58, 0.16))
	var red_tool_m := _pbr_mat("powdercoat", Color(0.68, 0.18, 0.16))
	var blue_bin_m := _pbr_mat("powdercoat", Color(0.20, 0.42, 0.66))
	var wood_m := _pbr_mat("wood", Color(0.56, 0.44, 0.30))
	var rubber_m := _pbr_mat("rubber", Color(0.14, 0.15, 0.17))
	var med_wht_m := _pbr_mat("ceramic", Color(0.88, 0.90, 0.91))
	var med_teal_m := _pbr_mat("leather", Color(0.22, 0.54, 0.56))
	var esd_mat_m := _pbr_mat("rubber", Color(0.18, 0.32, 0.46))

	# =========================================================================
	# 1. B-01 (SW, x in [-10.85..-5.725], z in [-5.05..-0.95]): COMPACT NOC / SOC COMMAND BAY
	#    Cal's TeleopRig_1 + Nadya's TeleopRig_2 + SCADA/DTN Rack + H1_NOC_StatusLabel Wall!
	# =========================================================================
	_build_h1_teleop_rig(fit, "TeleopRig_1", -9.52, ftop, -4.02, Color(0.82, 0.48, 0.16), Color(0.18, 0.62, 0.74), 0.80)
	_build_h1_teleop_rig(fit, "TeleopRig_2", -7.08, ftop, -4.02, Color(0.16, 0.64, 0.72), Color(0.24, 0.76, 0.46), 0.80)

	# Wall-Mounted Live NOC / SOC & Wave 2 (H4-H6) Construction Status Wall on East divider of B-01 (x = -5.76, facing -X)
	var nw_x := -5.76
	var nw_y := ftop + 1.48
	var nw_z := -2.55
	_prop_pbr_box(Vector3(0.065, 1.24, 2.68), bezel_m, Vector3(nw_x, nw_y, nw_z), fit, false, true)
	_emissive_box(Vector3(0.014, 1.12, 2.54), Color(0.04, 0.08, 0.12), Color(0.06, 0.14, 0.22), 0.42, Vector3(nw_x - 0.036, nw_y, nw_z), fit)
	_emissive_box(Vector3(0.018, 0.034, 2.54), Color(0.86, 0.54, 0.14), Color(0.95, 0.60, 0.16), 1.35, Vector3(nw_x - 0.038, nw_y + 0.54, nw_z), fit)
	_prop_pbr_box(Vector3(0.32, 0.040, 2.00), frame_m, Vector3(nw_x - 0.17, ftop + 0.74, nw_z), fit, true, true)

	var noc_lbl := Label3D.new()
	noc_lbl.name = "H1_NOC_StatusLabel"
	noc_lbl.add_to_group("h1_noc_status_board")
	noc_lbl.text = "H1 NOC / SOC  ·  WAVE 2 (H4–H6) TELEOPS\nSOL 001  |  PHASE 1: SITE PREP  |  ACTIVE: H4\nWALL HEIGHT: 0.00 m  |  500V DC BUS: NOMINAL\nSHIFT CREW: NADYA (GANTRY) · CAL (EXCAVATOR)"
	noc_lbl.font_size = 40
	noc_lbl.pixel_size = 0.0019
	noc_lbl.modulate = Color(0.86, 0.95, 0.98)
	noc_lbl.outline_size = 4
	noc_lbl.outline_modulate = Color(0.03, 0.05, 0.08)
	noc_lbl.position = Vector3(nw_x - 0.052, nw_y - 0.02, nw_z)
	noc_lbl.rotation = Vector3(0.0, -PI * 0.5, 0.0)
	fit.add_child(noc_lbl)

	# Ruggedized Outpost SCADA / Utility Metering & DTN Historian Rack w/ Glycol Coldplate on West wall (x=-10.58, z=-2.15)
	var scada_root := Node3D.new()
	scada_root.name = "H1_NOC_SCADA_Rack"
	fit.add_child(scada_root)
	_prop_pbr_box(Vector3(0.66, 1.98, 0.92), frame_m, Vector3(-10.58, ftop + 0.99, -2.15), scada_root, true, true)
	for rui in range(5):
		_prop_pbr_box(Vector3(0.03, 0.22, 0.78), steel_dk_m, Vector3(-10.24, ftop + 0.34 + float(rui) * 0.32, -2.15), scada_root, false, false)
		_emissive_box(Vector3(0.012, 0.024, 0.24), Color(0.08, 0.30, 0.20), Color(0.18, 0.88, 0.52), 1.15, Vector3(-10.22, ftop + 0.36 + float(rui) * 0.32, -2.15), scada_root)
	var pg_blu_m := _pbr_mat("powdercoat", Color(0.18, 0.44, 0.72))
	var pg_ret_m := _pbr_mat("powdercoat", Color(0.72, 0.36, 0.20))
	_prop_cyl(0.022, 0.022, 1.96, pg_blu_m, Vector3(-10.54, ftop + 1.00, -1.64), scada_root, Vector3.ZERO, false, 10)
	_prop_cyl(0.022, 0.022, 1.96, pg_ret_m, Vector3(-10.44, ftop + 1.00, -1.64), scada_root, Vector3.ZERO, false, 10)

	# =========================================================================
	# 2. MERGED B-03 + B-04 (x in [0.15..10.85], z in [-5.05..-0.95], 44.5 m2):
	#    NADYA KOROLEVA'S FULL-SCALE HEAVY MACHINE, FABRICATION & NOZZLE SHOP!
	# =========================================================================
	# 2A. HERO GLB: FULL-SIZE FLOOR-STANDING 5-AXIS CNC MACHINING CENTER (2.34 x 2.20 x 1.80 m at x=1.65, z=-4.15)
	var cnc_root := Node3D.new()
	cnc_root.name = "H1_Shop_CNC_5Axis"
	fit.add_child(cnc_root)
	var cnc_glb := _mount_lab_hero_glb(
		cnc_root,
		"H1_Shop_CNC_5Axis_GLB",
		LAB_GLB_H1_CNC,
		Vector3(1.65, ftop, -4.15),
		0.0,
		Vector3(2.34, 2.20, 1.80)
	)
	if cnc_glb == null:
		_prop_pbr_box(Vector3(2.34, 2.20, 1.80), cab_lt_m, Vector3(1.65, ftop + 1.10, -4.15), cnc_root, true, true)

	# 2B/2C. HERO GLB: UNIFIED INDUSTRIAL DRILL PRESS & TWIN PEDESTAL GRINDER (1.55 x 1.74 x 0.70 m at x=4.55, z=-4.70)
	var dp_root := Node3D.new()
	dp_root.name = "H1_Shop_DrillPress"
	fit.add_child(dp_root)
	var gr_marker := Node3D.new()
	gr_marker.name = "H1_Shop_Grinders"
	gr_marker.position = Vector3(4.55, ftop, -4.70)
	dp_root.add_child(gr_marker)
	var gd_glb := _mount_lab_hero_glb(
		dp_root,
		"H1_Shop_GrinderDrill_GLB",
		LAB_GLB_H1_GRINDER_DRILL,
		Vector3(4.55, ftop, -4.70),
		0.0,
		Vector3(1.55, 1.74, 0.70)
	)
	if gd_glb == null:
		_prop_pbr_box(Vector3(1.55, 1.74, 0.70), frame_m, Vector3(4.55, ftop + 0.87, -4.70), dp_root, true, true)

	# 2D. BIG HONKING FLAT STEEL/BUTCHER-BLOCK ASSEMBLY & LAYOUT WORKTABLES!
	# Main Central Assembly Island (3.00 m x 1.12 m flat worktop at x=5.45, z=-2.55)
	var wt1 := Node3D.new()
	wt1.name = "H1_Shop_Worktable_Main"
	fit.add_child(wt1)
	var t1x := 5.45
	var t1z := -2.55
	_prop_pbr_box(Vector3(3.00, 0.072, 1.12), wood_m, Vector3(t1x, ftop + 0.90, t1z), wt1, true, true)
	_prop_pbr_box(Vector3(2.86, 0.036, 0.96), steel_dk_m, Vector3(t1x, ftop + 0.24, t1z), wt1, false, true)
	for lx: float in [t1x - 1.38, t1x, t1x + 1.38]:
		for lz: float in [t1z - 0.46, t1z + 0.46]:
			_prop_pbr_box(Vector3(0.075, 0.88, 0.075), frame_m, Vector3(lx, ftop + 0.44, lz), wt1, false, true)
	# Heavy machinist vise on SW corner + H4-H6 blueprint rolls + wire basket of milled Player fixed-LED brackets!
	_prop_pbr_box(Vector3(0.24, 0.18, 0.30), blue_bin_m, Vector3(t1x - 1.24, ftop + 1.02, t1z + 0.34), wt1, false, true)
	_prop_cyl(0.012, 0.012, 0.28, steel_m, Vector3(t1x - 1.24, ftop + 1.00, t1z + 0.52), wt1, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	for rz: float in [t1z - 0.24, t1z - 0.10]:
		_prop_cyl(0.034, 0.034, 0.72, med_wht_m, Vector3(t1x + 0.88, ftop + 0.97, rz), wt1, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	# Milled aluminum fixed-LED bracket wire basket for Player!
	_prop_pbr_box(Vector3(0.42, 0.14, 0.30), steel_dk_m, Vector3(t1x + 1.12, ftop + 1.00, t1z + 0.26), wt1, false, false)
	for bi in range(4):
		_prop_pbr_box(Vector3(0.07, 0.05, 0.22), steel_m, Vector3(t1x + 0.98 + float(bi) * 0.09, ftop + 1.06, t1z + 0.26), wt1, false, false)

	# Second Big Honking Steel Layout & Nozzle-Rebuild Worktable (2.40 m x 0.98 m at x=8.75, z=-4.44)
	var wt2 := Node3D.new()
	wt2.name = "H1_Shop_Worktable_Layout"
	fit.add_child(wt2)
	var t2x := 8.75
	var t2z := -4.44
	_prop_pbr_box(Vector3(2.40, 0.064, 0.98), steel_m, Vector3(t2x, ftop + 0.90, t2z), wt2, true, true)
	for lx: float in [t2x - 1.10, t2x + 1.10]:
		for lz: float in [t2z - 0.42, t2z + 0.42]:
			_prop_pbr_box(Vector3(0.075, 0.88, 0.075), frame_m, Vector3(lx, ftop + 0.44, lz), wt2, false, true)
	_prop_pbr_box(Vector3(0.96, 0.74, 0.78), red_tool_m, Vector3(t2x - 0.52, ftop + 0.39, t2z), wt2, true, true)
	# Lavacrete 3D-Printer Nozzle Rebuild Jig on East half of layout table + translucent amber TIG weld curtain
	for gx: float in [t2x + 0.34, t2x + 0.86]:
		_prop_cyl(0.022, 0.022, 0.76, steel_m, Vector3(gx, ftop + 1.30, t2z - 0.14), wt2, Vector3.ZERO, false, 10)
	_prop_pbr_box(Vector3(0.62, 0.075, 0.12), hazard_m, Vector3(t2x + 0.60, ftop + 1.68, t2z - 0.14), wt2, false, false)
	_prop_cyl(0.13, 0.055, 0.40, brass_m, Vector3(t2x + 0.60, ftop + 1.32, t2z - 0.14), wt2, Vector3.ZERO, false, 16)
	var weld_curtain_m := StandardMaterial3D.new()
	weld_curtain_m.albedo_color = Color(0.86, 0.46, 0.12, 0.46)
	weld_curtain_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	weld_curtain_m.roughness = 0.35
	var wc_mi := _prop_pbr_box(Vector3(0.024, 1.90, 1.40), weld_curtain_m, Vector3(7.32, ftop + 1.06, -4.30), wt2, false, false)
	wc_mi.set_meta("no_batch", true)
	# East wall Al/Ti/SS Bar-Stock Rack (x=10.65, z=-2.95)
	_prop_pbr_box(Vector3(0.46, 1.96, 1.72), frame_m, Vector3(10.68, ftop + 0.98, -2.95), fit, true, true)
	for sy: float in [0.46, 0.96, 1.46]:
		_prop_cyl(0.032, 0.032, 1.54, steel_m if sy < 1.2 else brass_m, Vector3(10.50, ftop + sy, -2.95), fit, Vector3(PI * 0.5, 0.0, 0.0), false, 12)

	# 2E. Shop Specialized Utilities: 600 m3/hr Cyclonic Basalt-Dust & Weld-Fume Extractor + 50 L 8-Bar Air Receiver!
	var dust_root := Node3D.new()
	dust_root.name = "H1_Shop_DustExtractor"
	fit.add_child(dust_root)
	_prop_cyl(0.28, 0.12, 0.92, hazard_m, Vector3(0.56, ftop + 1.36, -2.05), dust_root, Vector3.ZERO, true, 16)
	_prop_cyl(0.24, 0.24, 0.72, steel_dk_m, Vector3(0.56, ftop + 0.38, -2.05), dust_root, Vector3.ZERO, true, 16)
	var riser_h := (BASEMENT_CEIL_Y + 0.02) - (ftop + 1.78)
	_prop_cyl(0.085, 0.085, riser_h, steel_m, Vector3(0.56, (ftop + 1.78) + riser_h * 0.5, -2.05), dust_root, Vector3.ZERO, false, 14)
	_prop_cyl(0.135, 0.135, 0.035, steel_dk_m, Vector3(0.56, BASEMENT_CEIL_Y - 0.015, -2.05), dust_root, Vector3.ZERO, false, 14)

	var air_root := Node3D.new()
	air_root.name = "H1_Shop_AirCompressor"
	fit.add_child(air_root)
	_prop_cyl(0.20, 0.20, 0.92, blue_bin_m, Vector3(9.88, ftop + 0.34, -1.58), air_root, Vector3(0.0, 0.0, PI * 0.5), true, 18)
	_prop_pbr_box(Vector3(0.38, 0.26, 0.24), steel_dk_m, Vector3(9.88, ftop + 0.64, -1.58), air_root, false, true)
	# Nadya's Shop Queue & Block 2 Wall-Cure Whiteboard on South wall (x=6.60, z=-5.04)
	HabUtilitiesBuilder._add_board_label(fit, Vector3(6.60, ftop + 1.62, -5.02), 0.0, Vector2(1.42, 0.68),
		Color(0.92, 0.93, 0.90), Color(0.18, 0.16, 0.14),
		"NADYA · MACHINE & NOZZLE SHOP\nBLOCK 2 ROOF CURE: 0/36 -> 36/36\nSHOP QUEUE: H2 PLAYER\n6x FIXED-HEIGHT LED BRACKETS (PAID)")

	# =========================================================================
	# 3. B-02 (SOUTH-CENTER): CENTRAL OUTPOST UTILITIES CORE (WATER / UPA / OGA / 500V DC / CDRA)
	#    (x in [-5.425..-0.15], z in [-5.10..-0.95] — built via HabUtilitiesBuilder)
	# =========================================================================
	HabUtilitiesBuilder.build_h1_central_utilities_core(self, fit)

	# =========================================================================
	# 4. MED M-01 (NW-CENTER): DR. SAMIRA'S POSITIVE-PRESSURE ER / TRAUMA BAY
	#    (x in [-6.55..-2.55], z in [0.95..5.40], door at x=-4.55 z=0.80)
	# =========================================================================
	# Articulated Clinical Exam / Trauma Bed centered at (-4.55, ftop, 3.72)
	var bed_x := -4.55
	var bed_z := 3.72
	_prop_pbr_box(Vector3(0.68, 0.46, 1.48), med_wht_m, Vector3(bed_x, ftop + 0.23, bed_z), fit, true, true)
	_prop_pbr_box(Vector3(0.96, 0.10, 2.04), steel_m, Vector3(bed_x, ftop + 0.51, bed_z), fit, true, true)
	_prop_pbr_box(Vector3(0.90, 0.13, 1.96), med_teal_m, Vector3(bed_x, ftop + 0.625, bed_z), fit, false, true)
	_prop_pbr_box(Vector3(0.84, 0.12, 0.42), med_teal_m, Vector3(bed_x, ftop + 0.72, bed_z + 0.72), fit, false, false, Vector3(-0.26, 0.0, 0.0))
	for sx: float in [-0.47, 0.47]:
		_prop_cyl(0.014, 0.014, 1.24, steel_m, Vector3(bed_x + sx, ftop + 0.76, bed_z - 0.06), fit, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	# Overhead articulated clinical exam lamp ring (purely emissive lens, ZERO extra OmniLight3D)
	_prop_cyl(0.024, 0.024, 0.56, med_wht_m, Vector3(bed_x, BASEMENT_CEIL_Y - 0.28, bed_z + 0.10), fit, Vector3.ZERO, false, 12)
	_prop_cyl(0.24, 0.28, 0.075, med_wht_m, Vector3(bed_x, BASEMENT_CEIL_Y - 0.58, bed_z + 0.10), fit, Vector3.ZERO, false, 18)
	_emissive_box(Vector3(0.32, 0.016, 0.32), Color(0.94, 0.98, 1.0), Color(0.94, 0.98, 1.0), 1.4, Vector3(bed_x, BASEMENT_CEIL_Y - 0.62, bed_z + 0.10), fit)

	# Rolling Vitals Monitor Cart & IV Stand beside bed head (-5.45, ftop, 4.20)
	var vm_x := -5.45
	var vm_z := 4.20
	_prop_pbr_box(Vector3(0.46, 0.88, 0.46), med_wht_m, Vector3(vm_x, ftop + 0.46, vm_z), fit, true, true)
	_prop_pbr_box(Vector3(0.42, 0.32, 0.06), bezel_m, Vector3(vm_x, ftop + 1.12, vm_z), fit, false, false, Vector3(0.0, 0.48, 0.0))
	_emissive_box(Vector3(0.36, 0.25, 0.012), Color(0.05, 0.14, 0.18), Color(0.14, 0.82, 0.52), 0.92, Vector3(vm_x + 0.025, ftop + 1.12, vm_z - 0.032), fit, 0.48)
	_prop_cyl(0.014, 0.016, 1.85, steel_m, Vector3(vm_x + 0.26, ftop + 0.925, vm_z + 0.32), fit, Vector3.ZERO, false, 10)
	_prop_cyl(0.045, 0.045, 0.20, Color(0.86, 0.94, 0.98) if false else med_wht_m, Vector3(vm_x + 0.26, ftop + 1.66, vm_z + 0.32), fit, Vector3.ZERO, false, 10)

	# Sterile Pharmacy & Medical Supply Locker along East wall (x = -2.84, z = 3.45)
	var ph_x := -2.84
	var ph_z := 3.45
	_prop_pbr_box(Vector3(0.48, 2.02, 2.30), med_wht_m, Vector3(ph_x, ftop + 1.01, ph_z), fit, true, true)
	_prop_pbr_box(Vector3(0.024, 0.06, 2.24), red_tool_m, Vector3(ph_x - 0.25, ftop + 1.92, ph_z), fit, false, false)
	for pi in range(3):
		var pz := ph_z - 0.72 + float(pi) * 0.72
		_add_bar_handle(fit, Vector3(ph_x - 0.255, ftop + 1.12, pz), 0.26, "y", Vector3(-1.0, 0.0, 0.0), steel_m, 0.008)

	# Blood & Water Clinical Assay Workbench along West wall (x = -6.20, z = 2.65)
	var aw_x := -6.20
	var aw_z := 2.65
	_prop_pbr_box(Vector3(0.62, 0.86, 1.80), med_wht_m, Vector3(aw_x, ftop + 0.43, aw_z), fit, true, true)
	_prop_pbr_box(Vector3(0.66, 0.040, 1.84), steel_m, Vector3(aw_x, ftop + 0.88, aw_z), fit, false, false)
	# Compact bench centrifuge + optical microscope + clinical terminal
	_prop_cyl(0.16, 0.18, 0.24, med_wht_m, Vector3(aw_x + 0.02, ftop + 1.02, aw_z - 0.48), fit, Vector3.ZERO, false, 16)
	_prop_pbr_box(Vector3(0.18, 0.34, 0.22), bezel_m, Vector3(aw_x + 0.04, ftop + 1.07, aw_z + 0.06), fit, false, false)
	_prop_pbr_box(Vector3(0.08, 0.30, 0.42), bezel_m, Vector3(aw_x - 0.14, ftop + 1.18, aw_z + 0.56), fit, false, false)
	_emissive_box(Vector3(0.012, 0.24, 0.36), Color(0.10, 0.24, 0.30), Color(0.18, 0.62, 0.74), 0.82, Vector3(aw_x - 0.095, ftop + 1.18, aw_z + 0.56), fit)

	# =========================================================================
	# 5. BASEMENT NE SOLID-SLAB ALCOVE: ISS FOLD-AWAY COUNTERMEASURE GYM (H1-GYM-01)
	#    (x in [7.20..10.90], z in [2.80..5.42], clears col (6.70, 2.35) & shifted Bay 3B)
	# =========================================================================
	var gym_root := Node3D.new()
	gym_root.name = "H1_Gym_Root"
	fit.add_child(gym_root)

	_add_wall_plaque(gym_root, Vector3(8.65, ftop + 2.15, 5.46), PI, "H1-GYM-01", "COUNTERMEASURE GYM", Color(0.24, 0.68, 0.54))

	# Elastomeric vibration-damping EPDM rubber floor mat on the solid sintered-basalt slab
	_prop_pbr_box(Vector3(3.52, 0.018, 2.48), rubber_m, Vector3(9.05, ftop + 0.009, 4.14), gym_root, false, false)
	_prop_pbr_box(Vector3(3.54, 0.020, 0.045), hazard_m, Vector3(9.05, ftop + 0.010, 2.91), gym_root, false, false)
	_prop_pbr_box(Vector3(0.045, 0.020, 2.48), hazard_m, Vector3(7.30, ftop + 0.010, 4.14), gym_root, false, false)

	# 5A. H1_Gym_TreadmillPivot (ISS T2 / COLBERT-inspired fold-down treadmill on North wall x = 7.95)
	var tm_x := 7.95
	var tm_z := 5.34
	# Fixed wall shock-isolator mounting frame
	_prop_pbr_box(Vector3(1.12, 1.82, 0.08), frame_m, Vector3(tm_x, ftop + 0.94, 5.44), gym_root, true, true)
	_prop_pbr_box(Vector3(1.16, 0.08, 0.14), hazard_m, Vector3(tm_x, ftop + 0.08, 5.38), gym_root, false, false)

	var tm_pivot := Node3D.new()
	tm_pivot.name = "H1_Gym_TreadmillPivot"
	tm_pivot.position = Vector3(tm_x, ftop + 0.09, tm_z)
	tm_pivot.rotation_degrees.x = _h1_gym_treadmill_target_deg # stowed +86 deg against North wall by default
	gym_root.add_child(tm_pivot)
	_h1_gym_treadmill_pivot = tm_pivot

	# Running deck extending South (-Z) from wall hinge (local z in [-1.60..0.0])
	_prop_pbr_box(Vector3(0.96, 0.11, 1.60), frame_m, Vector3(0.0, 0.0, -0.80), tm_pivot, false, true)
	_prop_pbr_box(Vector3(0.68, 0.018, 1.44), rubber_m, Vector3(0.0, 0.062, -0.80), tm_pivot, false, false)
	for rz_off: float in [-0.08, -1.52]:
		_prop_cyl(0.052, 0.052, 0.72, steel_m, Vector3(0.0, 0.0, rz_off), tm_pivot, Vector3(0.0, 0.0, PI * 0.5), false, 14)
	# ISS SLD bungee load-harness side rails & telemetry console pod
	for sx: float in [-0.46, 0.46]:
		_prop_cyl(0.020, 0.022, 0.96, steel_m, Vector3(sx, 0.50, -0.14), tm_pivot, Vector3.ZERO, false, 10)
		_prop_cyl(0.018, 0.018, 0.78, hazard_m, Vector3(sx, 0.96, -0.46), tm_pivot, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
		# Bungee load-harness tether cord & waist strap anchors
		_prop_cyl(0.012, 0.012, 0.68, blue_bin_m, Vector3(sx * 0.88, 0.42, -0.82), tm_pivot, Vector3(0.0, 0.0, sx * 0.18), false, 8)
	_prop_pbr_box(Vector3(0.56, 0.18, 0.12), bezel_m, Vector3(0.0, 1.04, -0.14), tm_pivot, false, false, Vector3(-0.35, 0.0, 0.0))
	_emissive_box(Vector3(0.42, 0.10, 0.012), Color(0.08, 0.24, 0.18), Color(0.18, 0.78, 0.54), 0.75, Vector3(0.0, 1.04, -0.205), tm_pivot)
	_mark_subtree_no_batch(tm_pivot)

	# 5B. H1_Gym_BikePivot (ISS CEVIS-inspired wall-stowing cycle ergometer on North wall x = 9.35)
	var bk_x := 9.35
	var bk_z := 5.34
	_prop_pbr_box(Vector3(0.76, 1.38, 0.08), frame_m, Vector3(bk_x, ftop + 0.72, 5.44), gym_root, true, true)

	var bk_pivot := Node3D.new()
	bk_pivot.name = "H1_Gym_BikePivot"
	bk_pivot.position = Vector3(bk_x, ftop + 0.09, bk_z)
	bk_pivot.rotation_degrees.x = _h1_gym_bike_target_deg # stowed +82 deg flush against North wall by default
	gym_root.add_child(bk_pivot)
	_h1_gym_bike_pivot = bk_pivot

	# Cycle ergometer base, flywheel shroud, crankset, saddle mast & handlebars (local z in [-0.98..0.0])
	_prop_pbr_box(Vector3(0.54, 0.06, 0.96), frame_m, Vector3(0.0, 0.0, -0.48), bk_pivot, false, true)
	_prop_cyl(0.24, 0.24, 0.12, cab_lt_m, Vector3(0.0, 0.34, -0.26), bk_pivot, Vector3(0.0, 0.0, PI * 0.5), false, 18)
	_prop_cyl(0.045, 0.045, 0.34, steel_m, Vector3(0.0, 0.30, -0.50), bk_pivot, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	_prop_cyl(0.022, 0.024, 0.72, steel_dk_m, Vector3(0.0, 0.42, -0.76), bk_pivot, Vector3(0.22, 0.0, 0.0), false, 10)
	_prop_pbr_box(Vector3(0.20, 0.075, 0.28), rubber_m, Vector3(0.0, 0.80, -0.84), bk_pivot, false, false)
	_prop_cyl(0.022, 0.024, 0.86, steel_dk_m, Vector3(0.0, 0.52, -0.24), bk_pivot, Vector3(-0.20, 0.0, 0.0), false, 10)
	_prop_cyl(0.018, 0.018, 0.48, rubber_m, Vector3(0.0, 0.96, -0.32), bk_pivot, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_prop_pbr_box(Vector3(0.26, 0.14, 0.06), bezel_m, Vector3(0.0, 0.98, -0.24), bk_pivot, false, false, Vector3(-0.40, 0.0, 0.0))
	_mark_subtree_no_batch(bk_pivot)

	# 5C. H1_Gym_ResistiveRack (ISS ARED / NASA E4D-inspired dual-flywheel pulley & squat bar on East wall)
	var rr_root := Node3D.new()
	rr_root.name = "H1_Gym_ResistiveRack"
	rr_root.position = Vector3(10.74, ftop, 3.95)
	gym_root.add_child(rr_root)

	# Knurled aluminum footplate + wall-anchored dual guide columns
	_prop_pbr_box(Vector3(0.92, 0.036, 1.54), steel_m, Vector3(-0.34, 0.028, 0.0), rr_root, false, false)
	_prop_pbr_box(Vector3(0.18, 2.16, 1.56), frame_m, Vector3(0.12, 1.08, 0.0), rr_root, true, true)
	for rz: float in [-0.56, 0.56]:
		_prop_pbr_box(Vector3(0.10, 2.12, 0.10), steel_dk_m, Vector3(-0.04, 1.06, rz), rr_root, false, true)
		# Dual inertial flywheel vacuum-resistance canisters at base
		_prop_cyl(0.19, 0.19, 0.24, steel_m, Vector3(-0.14, 0.26, rz), rr_root, Vector3(0.0, 0.0, PI * 0.5), false, 18)
		_prop_cyl(0.195, 0.195, 0.035, hazard_m, Vector3(-0.27, 0.26, rz), rr_root, Vector3(0.0, 0.0, PI * 0.5), false, 18)
		# Upper pulley sheaves + vertical tension cables
		_prop_cyl(0.075, 0.075, 0.04, brass_m, Vector3(-0.14, 2.02, rz), rr_root, Vector3(0.0, 0.0, PI * 0.5), false, 14)
		_prop_cyl(0.008, 0.008, 1.72, steel_m, Vector3(-0.14, 1.14, rz), rr_root, Vector3.ZERO, false, 8)
	# Horizontal knurled squat / deadlift bar racked cleanly across the dual columns
	_prop_cyl(0.020, 0.020, 1.62, steel_m, Vector3(-0.20, 1.28, 0.0), rr_root, Vector3(PI * 0.5, 0.0, 0.0), false, 14)
	for bz_end: float in [-0.74, 0.74]:
		_prop_cyl(0.044, 0.044, 0.08, hazard_m, Vector3(-0.20, 1.28, bz_end), rr_root, Vector3(PI * 0.5, 0.0, 0.0), false, 14)
	# Crew hydration sports bottle resting on the knurled aluminum gym footplate corner
	_mount_drinkware_glb(rr_root, DRINK_GLB_SPORTS_BOTTLE, Vector3(-0.62, 0.046, 0.62), -0.6, true)

func _build_stair_stack(hab_root: Node3D) -> Node3D:
	## Upgraded W–E ship's stair across H1/H2/H3:
	## anti-slip ribbed metallic treads with contrasting safety nosing, flanged C-channel steel stringers,
	## cylindrical tubular stainless handrails + balusters + wall brackets/return loops,
	## crisp stairwell opening fascia, and smooth ramp + vertical guard collision.
	var root := Node3D.new()
	root.name = "StairStack"
	hab_root.add_child(root)
	var sd: Dictionary = _stair_dims()
	var steps: int = sd.steps
	var rise: float = sd.rise
	var run: float = sd.run
	var width: float = sd.width
	var living_top: float = sd.living_top
	var start_x: float = sd.start_x
	var end_x: float = sd.end_x
	var basement_top: float = sd.basement_top
	var z: float = sd.z

	var run_len: float = float(steps) * run
	var ramp_angle := atan(sd.drop / run_len)
	var ramp_len := sqrt(sd.drop * sd.drop + run_len * run_len)
	var mid_y := (living_top + basement_top) * 0.5
	var mid_x := (start_x + end_x) * 0.5

	var tread_m := _pbr_mat("brushed_steel", Color(0.30, 0.33, 0.37))
	var rib_m := _pbr_mat("brushed_steel", Color(0.46, 0.49, 0.53))
	var nosing_m := _pbr_mat("powdercoat", Color(0.76, 0.60, 0.28))
	var stringer_m := _pbr_mat("powdercoat", Color(0.21, 0.23, 0.26))
	var fascia_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	var rail_m := _pbr_mat("brushed_steel", Color(0.68, 0.70, 0.73))
	var post_m := _pbr_mat("powdercoat", Color(0.28, 0.30, 0.34))

	# Smooth invisible ramp collider aligned flush with top-west landing (zero tread snag)
	var ramp_t := 0.08
	var ramp_pos := Vector3(
		mid_x - sin(ramp_angle) * ramp_t * 0.5,
		mid_y - cos(ramp_angle) * ramp_t * 0.5 + 0.004,
		z
	)
	var ramp := _box(
		Vector3(ramp_len, ramp_t, width * 0.94),
		STEEL.darkened(0.32),
		ramp_pos,
		root,
		1.0,
		true
	)
	ramp.rotation.z = -ramp_angle
	ramp.mesh = null

	# Anti-slip ribbed metallic stair treads + contrasting safety nosing + side mounting cleats
	var tread_d := run * 1.18
	var tread_t := 0.042
	for i in range(steps):
		var step_top := living_top - (float(i) + 0.5) * rise
		var x := start_x + (float(i) + 0.5) * run
		# Main folded steel tread pan
		_prop_pbr_box(Vector3(tread_d, tread_t, width), tread_m, Vector3(x, step_top - tread_t * 0.5, z), root, false, true)
		# 4 crisp anti-slip traction ribs running across the tread width
		for r_idx in range(4):
			var rx := x - tread_d * 0.30 + float(r_idx) * (tread_d * 0.175)
			_prop_pbr_box(Vector3(0.011, 0.006, width * 0.92), rib_m, Vector3(rx, step_top + 0.003, z), root, false, false)
		# Contrasting non-slip leading-edge safety nosing strip
		_prop_pbr_box(Vector3(0.028, 0.010, width * 0.98), nosing_m, Vector3(x + tread_d * 0.43, step_top + 0.004, z), root, false, false)
		# Side structural tread support cleats bolted to the stringers
		for side: float in [-1.0, 1.0]:
			_prop_pbr_box(Vector3(tread_d * 0.78, 0.065, 0.018), stringer_m, Vector3(x, step_top - tread_t - 0.015, z + side * (width * 0.5 - 0.009)), root, false, false)

	# Structural C-channel side stringers, cylindrical tubular steel handrails, balusters & return loops
	var rail_rot_z := PI * 0.5 - ramp_angle # cylinder local +Y tilted along descending stair slope
	var slope_dir := Vector3(cos(ramp_angle), -sin(ramp_angle), 0.0)
	var normal_up := Vector3(sin(ramp_angle), cos(ramp_angle), 0.0)
	for side: float in [-1.0, 1.0]:
		var sz: float = z + side * (width * 0.5 + 0.042)
		# Main C-channel stringer web + top/bottom structural flanges
		var str_web := _prop_pbr_box(Vector3(ramp_len + 0.12, 0.22, 0.036), stringer_m, Vector3(mid_x, mid_y - 0.05, sz), root, false, true)
		str_web.rotation.z = -ramp_angle
		for fl: float in [-1.0, 1.0]:
			var fl_pos := Vector3(mid_x, mid_y - 0.05, sz) + normal_up * (fl * 0.112)
			var flange := _prop_pbr_box(Vector3(ramp_len + 0.12, 0.024, 0.082), post_m, fl_pos, root, false, false)
			flange.rotation.z = -ramp_angle
		# Bolted floor landing gusset foot at bottom of stringer
		_prop_pbr_box(Vector3(0.24, 0.026, 0.12), post_m, Vector3(end_x + 0.05, basement_top + 0.013, sz), root, false, false)

		# Cylindrical brushed stainless top handrail + mid guard tube (exact flight span, zero overshoot)
		_prop_cyl(0.021, 0.021, ramp_len, rail_m, Vector3(mid_x, mid_y + 0.90, sz), root, Vector3(0.0, 0.0, rail_rot_z), true, 12)
		_prop_cyl(0.012, 0.012, ramp_len, rail_m, Vector3(mid_x, mid_y + 0.48, sz), root, Vector3(0.0, 0.0, rail_rot_z), false, 10)

		# Cylindrical vertical balusters cleanly meeting underside of handrail along the flight
		for frac: float in [0.0, 0.25, 0.50, 0.75, 1.0]:
			var px := lerpf(start_x, end_x, frac)
			var py := lerpf(living_top, basement_top, frac)
			_prop_cyl(0.015, 0.015, 0.89, post_m, Vector3(px, py + 0.445, sz), root, Vector3.ZERO, false, 10)
			_prop_cyl(0.024, 0.024, 0.020, rail_m, Vector3(px, py + 0.885, sz), root, Vector3.ZERO, false, 10)

		# Clean horizontal landing return bars + newel posts + machined elbow joints (zero dangling tubes)
		var elbow_m := SphereMesh.new()
		elbow_m.radius = 0.023
		elbow_m.height = 0.046
		elbow_m.radial_segments = 10
		elbow_m.rings = 6
		var top_elbow := Vector3(start_x, living_top + 0.90, sz)
		var bot_elbow := Vector3(end_x, basement_top + 0.90, sz)
		_prop_mesh(elbow_m, rail_m, top_elbow, root, Vector3.ZERO, false)
		_prop_mesh(elbow_m, rail_m, bot_elbow, root, Vector3.ZERO, false)
		_prop_cyl(0.021, 0.021, 0.16, rail_m, top_elbow - Vector3(0.08, 0.0, 0.0), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
		_prop_mesh(elbow_m, rail_m, top_elbow - Vector3(0.16, 0.0, 0.0), root, Vector3.ZERO, false)
		_prop_cyl(0.018, 0.018, 0.90, post_m, Vector3(start_x - 0.16, living_top + 0.45, sz), root, Vector3.ZERO, false, 10)
		_prop_cyl(0.032, 0.032, 0.016, rail_m, Vector3(start_x - 0.16, living_top + 0.008, sz), root, Vector3.ZERO, false, 10)
		_prop_cyl(0.021, 0.021, 0.16, rail_m, bot_elbow + Vector3(0.08, 0.0, 0.0), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
		_prop_mesh(elbow_m, rail_m, bot_elbow + Vector3(0.16, 0.0, 0.0), root, Vector3.ZERO, false)
		_prop_cyl(0.018, 0.018, 0.90, post_m, Vector3(end_x + 0.16, basement_top + 0.45, sz), root, Vector3.ZERO, false, 10)
		_prop_cyl(0.032, 0.032, 0.016, rail_m, Vector3(end_x + 0.16, basement_top + 0.008, sz), root, Vector3.ZERO, false, 10)

		# Clean vertical side-guide collider inset 8 cm from top/bottom landings (zero end snag)
		var guide_len := maxf(0.4, run_len - 0.16)
		var guide_h: float = float(sd.drop) + 0.65
		var guide := _box(
			Vector3(guide_len, guide_h, 0.06),
			STEEL,
			Vector3(mid_x, basement_top + guide_h * 0.5, sz + side * 0.02),
			root,
			1.0,
			true
		)
		guide.mesh = null

	# Clean stairwell floor-opening fascia cladding the 34 cm inter-floor slab edge + brushed aluminum rim
	var well_x0: float = start_x
	var well_x1: float = end_x + 0.15
	var well_z0: float = z - width * 0.5 - 0.10
	var well_z1: float = z + width * 0.5 + 0.10
	var fascia_h := LIVING_FLOOR_T + 0.01
	var fascia_yc := living_top - LIVING_FLOOR_T * 0.5
	var well_cx := (well_x0 + well_x1) * 0.5
	var well_cz := (well_z0 + well_z1) * 0.5
	var well_lx := well_x1 - well_x0
	var well_lz := well_z1 - well_z0
	_prop_pbr_box(Vector3(well_lx + 0.04, fascia_h, 0.028), fascia_m, Vector3(well_cx, fascia_yc, well_z1 + 0.010), root, false, false)
	_prop_pbr_box(Vector3(well_lx + 0.04, fascia_h, 0.028), fascia_m, Vector3(well_cx, fascia_yc, well_z0 - 0.010), root, false, false)
	_prop_pbr_box(Vector3(0.028, fascia_h, well_lz + 0.04), fascia_m, Vector3(well_x1 + 0.010, fascia_yc, well_cz), root, false, false)
	_prop_pbr_box(Vector3(0.028, fascia_h, well_lz + 0.04), fascia_m, Vector3(well_x0 - 0.010, fascia_yc, well_cz), root, false, false)
	# Brushed aluminum top trim collar around stairwell opening
	_prop_pbr_box(Vector3(well_lx + 0.06, 0.010, 0.042), rail_m, Vector3(well_cx, living_top + 0.005, well_z1 + 0.014), root, false, false)
	_prop_pbr_box(Vector3(0.042, 0.010, well_lz + 0.06), rail_m, Vector3(well_x1 + 0.014, living_top + 0.005, well_cz), root, false, false)
	_prop_pbr_box(Vector3(0.036, 0.010, well_lz + 0.04), nosing_m, Vector3(well_x0 - 0.012, living_top + 0.005, well_cz), root, false, false)

	# Ground-floor stairwell safety guardrail along NORTH and EAST edges (cylindrical tubular stainless + balusters)
	var guard_h := 1.02
	var guard_z_n := well_z1 + 0.032
	var guard_x_e := well_x1 + 0.032

	# North tubular safety guardrail
	var n_len := guard_x_e - well_x0 + 0.04
	var n_cx := (well_x0 + guard_x_e) * 0.5
	_prop_cyl(0.021, 0.021, n_len, rail_m, Vector3(n_cx, living_top + guard_h, guard_z_n), root, Vector3(0.0, 0.0, PI * 0.5), true, 12)
	_prop_cyl(0.012, 0.012, n_len, rail_m, Vector3(n_cx, living_top + guard_h * 0.56, guard_z_n), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_prop_cyl(0.012, 0.012, n_len, rail_m, Vector3(n_cx, living_top + guard_h * 0.28, guard_z_n), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_prop_pbr_box(Vector3(n_len, 0.095, 0.024), stringer_m, Vector3(n_cx, living_top + 0.048, guard_z_n), root, false, false)
	for bi in range(6):
		var px := lerpf(well_x0, guard_x_e, float(bi) / 5.0)
		var is_major := (bi == 0 or bi == 5)
		var pr := 0.018 if is_major else 0.012
		_prop_cyl(pr, pr, guard_h, post_m, Vector3(px, living_top + guard_h * 0.5, guard_z_n), root, Vector3.ZERO, false, 10)
		if is_major:
			_prop_cyl(0.034, 0.034, 0.016, rail_m, Vector3(px, living_top + 0.008, guard_z_n), root, Vector3.ZERO, false, 10)
	var n_col := _box(Vector3(n_len, guard_h + 0.08, 0.08), post_m.albedo_color if post_m is StandardMaterial3D else STEEL, Vector3(n_cx, living_top + (guard_h + 0.08) * 0.5, guard_z_n), root, 1.0, true)
	n_col.mesh = null

	# East tubular safety guardrail
	var e_z0 := well_z0 - 0.025
	var e_len := guard_z_n - e_z0 + 0.04
	var e_cz := (e_z0 + guard_z_n) * 0.5
	_prop_cyl(0.021, 0.021, e_len, rail_m, Vector3(guard_x_e, living_top + guard_h, e_cz), root, Vector3(PI * 0.5, 0.0, 0.0), true, 12)
	_prop_cyl(0.012, 0.012, e_len, rail_m, Vector3(guard_x_e, living_top + guard_h * 0.56, e_cz), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_prop_cyl(0.012, 0.012, e_len, rail_m, Vector3(guard_x_e, living_top + guard_h * 0.28, e_cz), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_prop_pbr_box(Vector3(0.024, 0.095, e_len), stringer_m, Vector3(guard_x_e, living_top + 0.048, e_cz), root, false, false)
	for bi in range(4):
		var pz := lerpf(e_z0, guard_z_n, float(bi) / 3.0)
		var is_major := (bi == 0 or bi == 3)
		var pr := 0.018 if is_major else 0.012
		_prop_cyl(pr, pr, guard_h, post_m, Vector3(guard_x_e, living_top + guard_h * 0.5, pz), root, Vector3.ZERO, false, 10)
		if is_major:
			_prop_cyl(0.034, 0.034, 0.016, rail_m, Vector3(guard_x_e, living_top + 0.008, pz), root, Vector3.ZERO, false, 10)
	var e_col := _box(Vector3(0.08, guard_h + 0.08, e_len), STEEL, Vector3(guard_x_e, living_top + (guard_h + 0.08) * 0.5, e_cz), root, 1.0, true)
	e_col.mesh = null

	print(
		"Stair W–E ship: steps=", steps,
		" rise=", snappedf(rise, 0.001),
		" run=", run,
		" angle=", snappedf(rad_to_deg(ramp_angle), 0.1), "deg",
		" drop=", snappedf(sd.drop, 0.01),
		" x ", snappedf(start_x, 0.01), "→", snappedf(end_x, 0.01),
		" z=", z
	)
	return root

const ROOF_PANEL_COUNT := 24

func _roof_panel_rise(px_mid: float) -> float:
	## Authentic CHAPEA stepped north-south span heights differentiating architectural zones
	var ax := absf(px_mid)
	if ax < 2.85:
		return 1.34
	elif ax < 5.65:
		return 1.12
	elif ax < 8.50:
		return 0.90
	return 0.68

func _roof_arch_profile(z: float) -> float:
	## Smooth C2 north-south barrel arch profile (finite slope at eaves, north-biased crown)
	var oz0 := H2_Z0 - WALL_T
	var oz1 := H2_Z1 + WALL_T
	var z_mid := (oz0 + oz1) * 0.5
	var z_half := (oz1 - oz0) * 0.5
	var nz := clampf((z - z_mid) / z_half, -1.0, 1.0)
	var c := maxf(0.0, cos(nz * PI * 0.5))
	return pow(c, 1.30) * (1.0 + 0.14 * nz)

func _roof_panel_y(rise: float, z: float, u: float) -> float:
	var y_eave := LIVING_Y + LIVING_WALL_H
	var az := _roof_arch_profile(z)
	var belly := 0.028 * maxf(0.0, 1.0 - u * u) * az
	return y_eave + rise * az + belly

func _roof_inner_y(x: float, z: float) -> float:
	## Exact underside height of the narrow north-south 3D-printed lavacrete panel at (x, z)
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)
	var idx := clampi(int(floorf((x - ox0) / pitch)), 0, ROOF_PANEL_COUNT - 1)
	var px0 := ox0 + float(idx) * pitch
	var px_mid := px0 + pitch * 0.5
	var u := clampf((x - px_mid) / (pitch * 0.5), -1.0, 1.0)
	return _roof_panel_y(_roof_panel_rise(px_mid), z, u)

func _st_flat_quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3) -> void:
	st.set_normal(n)
	st.add_vertex(a)
	st.set_normal(n)
	st.add_vertex(b)
	st.set_normal(n)
	st.add_vertex(c)
	st.set_normal(n)
	st.add_vertex(a)
	st.set_normal(n)
	st.add_vertex(c)
	st.set_normal(n)
	st.add_vertex(d)

func _st_smooth_quad(
	st: SurfaceTool,
	a: Vector3, na: Vector3,
	b: Vector3, nb: Vector3,
	c: Vector3, nc: Vector3,
	d: Vector3, nd: Vector3
) -> void:
	st.set_normal(na)
	st.add_vertex(a)
	st.set_normal(nb)
	st.add_vertex(b)
	st.set_normal(nc)
	st.add_vertex(c)
	st.set_normal(na)
	st.add_vertex(a)
	st.set_normal(nc)
	st.add_vertex(c)
	st.set_normal(nd)
	st.add_vertex(d)

func _add_bullnose_corner(
	st: SurfaceTool,
	center: Vector3,
	radius: float,
	sx: float,
	sz: float,
	v_segs: int,
	u_segs: int
) -> void:
	## Watertight smooth quarter-sphere fillet uniting outer W/E bullnose with N/S eave bullnose
	for iv in range(v_segs):
		var v0 := lerpf(PI * 0.5, -PI * 0.5, float(iv) / float(v_segs))
		var v1 := lerpf(PI * 0.5, -PI * 0.5, float(iv + 1) / float(v_segs))
		for iu in range(u_segs):
			var u0 := lerpf(0.0, PI * 0.5, float(iu) / float(u_segs))
			var u1 := lerpf(0.0, PI * 0.5, float(iu + 1) / float(u_segs))
			var n00 := Vector3(sx * cos(v0) * cos(u0), sin(v0), sz * cos(v0) * sin(u0)).normalized()
			var n10 := Vector3(sx * cos(v1) * cos(u0), sin(v1), sz * cos(v1) * sin(u0)).normalized()
			var n11 := Vector3(sx * cos(v1) * cos(u1), sin(v1), sz * cos(v1) * sin(u1)).normalized()
			var n01 := Vector3(sx * cos(v0) * cos(u1), sin(v0), sz * cos(v0) * sin(u1)).normalized()
			var p00 := center + n00 * radius
			var p10 := center + n10 * radius
			var p11 := center + n11 * radius
			var p01 := center + n01 * radius
			var n_avg := (n00 + n10 + n11 + n01).normalized()
			# Godot front faces have CW winding viewed from outside: (b-a)x(c-a) points inward (< 0 with n_avg)
			if (p10 - p00).cross(p11 - p00).dot(n_avg) > 0.0:
				_st_smooth_quad(st, p00, n00, p01, n01, p11, n11, p10, n10)
			else:
				_st_smooth_quad(st, p00, n00, p10, n10, p11, n11, p01, n01)

func _panel_normal(rise: float, z: float, u: float, half_w: float, is_top: bool) -> Vector3:
	var eps_z := 0.04
	var dz := (_roof_panel_y(rise, z + eps_z, u) - _roof_panel_y(rise, z - eps_z, u)) / (2.0 * eps_z)
	var eps_u := 0.04
	var dx := (_roof_panel_y(rise, z, u + eps_u) - _roof_panel_y(rise, z, u - eps_u)) / (2.0 * eps_u * half_w)
	if is_top:
		return Vector3(-dx, 1.0, -dz).normalized()
	return Vector3(dx, -1.0, dz).normalized()

func _append_roof_bay_geometry(
	i: int,
	st_panels: SurfaceTool,
	st_seals: SurfaceTool,
	st_barrier: SurfaceTool
) -> void:
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var oz0 := H2_Z0 - WALL_T
	var oz1 := H2_Z1 + WALL_T
	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)
	var gap := 0.015 # 3.0 cm crisp architectural reveal groove between adjacent N-S prefab spans
	var overhang := 0.10 # 10.0 cm rounded drip-edge overhang so semicircular bullnose clears outer walls cleanly
	var roof_z0 := oz0 - overhang
	var roof_z1 := oz1 + overhang
	var panel_t := 0.26 # 26 cm slab ensures >= 4 cm solid vertical overlap across every 22 cm bay step
	var eave_r := panel_t * 0.5 # 0.13 m semicircular rounded bullnose at N, S, outer W & outer E edges
	var step_edge_r := 0.085 # smooth quarter-round shoulder on stepped bay crests
	var z_segs := 40
	var u_segs := 4
	var cap_segs := 8
	var bevel_segs := 5

	var slot_x0 := ox0 + float(i) * pitch
	var slot_x1 := slot_x0 + pitch
	var px0 := (slot_x0 - overhang) if i == 0 else (slot_x0 + gap)
	var px1 := (slot_x1 + overhang) if i == ROOF_PANEL_COUNT - 1 else (slot_x1 - gap)
	var px_mid := (slot_x0 + slot_x1) * 0.5
	var half_w := maxf(0.1, (px1 - px0) * 0.5)
	var rise := _roof_panel_rise(px_mid)
	var rise_prev := _roof_panel_rise(slot_x0 - pitch * 0.5) if i > 0 else -1.0
	var rise_next := _roof_panel_rise(slot_x1 + pitch * 0.5) if i < ROOF_PANEL_COUNT - 1 else -1.0
	var is_outer_w := (i == 0)
	var is_outer_e := (i == ROOF_PANEL_COUNT - 1)
	var is_step_w := (i > 0) and (rise > rise_prev + 0.01)
	var is_step_e := (i < ROOF_PANEL_COUNT - 1) and (rise > rise_next + 0.01)
	var bot_x0 := (px0 + eave_r) if is_outer_w else px0
	var bot_x1 := (px1 - eave_r) if is_outer_e else px1

	for iz in range(z_segs):
		var za := lerpf(roof_z0, roof_z1, float(iz) / float(z_segs))
		var zb := lerpf(roof_z0, roof_z1, float(iz + 1) / float(z_segs))
		var az_a := _roof_arch_profile(za)
		var az_b := _roof_arch_profile(zb)
		var sr_w_a := (step_edge_r * clampf(az_a * 2.5, 0.0, 1.0)) if is_step_w else 0.0
		var sr_w_b := (step_edge_r * clampf(az_b * 2.5, 0.0, 1.0)) if is_step_w else 0.0
		var sr_e_a := (step_edge_r * clampf(az_a * 2.5, 0.0, 1.0)) if is_step_e else 0.0
		var sr_e_b := (step_edge_r * clampf(az_b * 2.5, 0.0, 1.0)) if is_step_e else 0.0
		var top_x0_a := bot_x0 if is_outer_w else (px0 + sr_w_a)
		var top_x0_b := bot_x0 if is_outer_w else (px0 + sr_w_b)
		var top_x1_a := bot_x1 if is_outer_e else (px1 - sr_e_a)
		var top_x1_b := bot_x1 if is_outer_e else (px1 - sr_e_b)

		# Curved underside soffit (bot_x0..bot_x1) + smooth outer top (top_x0..top_x1)
		for iu in range(u_segs):
			var t0 := float(iu) / float(u_segs)
			var t1 := float(iu + 1) / float(u_segs)
			var xa_b := lerpf(bot_x0, bot_x1, t0)
			var xb_b := lerpf(bot_x0, bot_x1, t1)
			var ua_b := clampf((xa_b - px_mid) / half_w, -1.0, 1.0)
			var ub_b := clampf((xb_b - px_mid) / half_w, -1.0, 1.0)

			var y00_b := _roof_panel_y(rise, za, ua_b)
			var y10_b := _roof_panel_y(rise, za, ub_b)
			var y01_b := _roof_panel_y(rise, zb, ua_b)
			var y11_b := _roof_panel_y(rise, zb, ub_b)

			var n00_b := _panel_normal(rise, za, ua_b, half_w, false)
			var n10_b := _panel_normal(rise, za, ub_b, half_w, false)
			var n01_b := _panel_normal(rise, zb, ua_b, half_w, false)
			var n11_b := _panel_normal(rise, zb, ub_b, half_w, false)
			_st_smooth_quad(
				st_panels,
				Vector3(xa_b, y00_b, za), n00_b,
				Vector3(xa_b, y01_b, zb), n01_b,
				Vector3(xb_b, y11_b, zb), n11_b,
				Vector3(xb_b, y10_b, za), n10_b
			)

			var x00_t := lerpf(top_x0_a, top_x1_a, t0)
			var x10_t := lerpf(top_x0_a, top_x1_a, t1)
			var x01_t := lerpf(top_x0_b, top_x1_b, t0)
			var x11_t := lerpf(top_x0_b, top_x1_b, t1)
			var u00_t := clampf((x00_t - px_mid) / half_w, -1.0, 1.0)
			var u10_t := clampf((x10_t - px_mid) / half_w, -1.0, 1.0)
			var u01_t := clampf((x01_t - px_mid) / half_w, -1.0, 1.0)
			var u11_t := clampf((x11_t - px_mid) / half_w, -1.0, 1.0)
			var y00_t := _roof_panel_y(rise, za, u00_t) + panel_t
			var y10_t := _roof_panel_y(rise, za, u10_t) + panel_t
			var y01_t := _roof_panel_y(rise, zb, u01_t) + panel_t
			var y11_t := _roof_panel_y(rise, zb, u11_t) + panel_t
			var n00_t := _panel_normal(rise, za, u00_t, half_w, true)
			var n10_t := _panel_normal(rise, za, u10_t, half_w, true)
			var n01_t := _panel_normal(rise, zb, u01_t, half_w, true)
			var n11_t := _panel_normal(rise, zb, u11_t, half_w, true)
			_st_smooth_quad(
				st_panels,
				Vector3(x00_t, y00_t, za), n00_t,
				Vector3(x10_t, y10_t, za), n10_t,
				Vector3(x11_t, y11_t, zb), n11_t,
				Vector3(x01_t, y01_t, zb), n01_t
			)

		# Continuous dual-layer internal photon-tight shadow barrier across full arch + overhangs
		if st_barrier != null:
			var ba := maxf(za, roof_z0 + 0.02)
			var bb := minf(zb, roof_z1 - 0.02)
			if bb > ba + 0.001:
				var bx0 := maxf(slot_x0 - 0.03, ox0 - overhang + 0.04)
				var bx1 := minf(slot_x1 + 0.03, ox1 + overhang - 0.04)
				for y_off: float in [0.06, 0.18]:
					var yb0 := _roof_panel_y(rise, ba, 0.0) + y_off
					var yb1 := _roof_panel_y(rise, bb, 0.0) + y_off
					_st_flat_quad(
						st_barrier,
						Vector3(bx0, yb0, ba),
						Vector3(bx1, yb0, ba),
						Vector3(bx1, yb1, bb),
						Vector3(bx0, yb1, bb),
						Vector3(0.0, 1.0, 0.0)
					)

		# West (-X) edge: full semicircular bullnose on outermost West edge, smooth shoulder + solid riser on bay step, crisp edge at prefab seam
		var ua_w_edge := clampf((bot_x0 - px_mid) / half_w, -1.0, 1.0)
		var ya_w := _roof_panel_y(rise, za, ua_w_edge)
		var yb_w := _roof_panel_y(rise, zb, ua_w_edge)
		if is_outer_w:
			var yca := ya_w + eave_r
			var ycb := yb_w + eave_r
			for ic in range(cap_segs):
				var a0 := lerpf(PI * 1.5, PI * 0.5, float(ic) / float(cap_segs))
				var a1 := lerpf(PI * 1.5, PI * 0.5, float(ic + 1) / float(cap_segs))
				var x0 := bot_x0 + cos(a0) * eave_r
				var x1 := bot_x0 + cos(a1) * eave_r
				var dy0 := sin(a0) * eave_r
				var dy1 := sin(a1) * eave_r
				var n0 := Vector3(cos(a0), sin(a0), 0.0).normalized()
				var n1 := Vector3(cos(a1), sin(a1), 0.0).normalized()
				_st_smooth_quad(
					st_panels,
					Vector3(x0, yca + dy0, za), n0,
					Vector3(x1, yca + dy1, za), n1,
					Vector3(x1, ycb + dy1, zb), n1,
					Vector3(x0, ycb + dy0, zb), n0
				)
		elif is_step_w:
			var ya_w_top := _roof_panel_y(rise, za, clampf((top_x0_a - px_mid) / half_w, -1.0, 1.0)) + panel_t
			var yb_w_top := _roof_panel_y(rise, zb, clampf((top_x0_b - px_mid) / half_w, -1.0, 1.0)) + panel_t
			var ya_w_sh := ya_w_top - sr_w_a
			var yb_w_sh := yb_w_top - sr_w_b
			_st_flat_quad(
				st_panels,
				Vector3(px0, ya_w, za),
				Vector3(px0, ya_w_sh, za),
				Vector3(px0, yb_w_sh, zb),
				Vector3(px0, yb_w, zb),
				Vector3(-1.0, 0.0, 0.0)
			)
			if sr_w_a > 0.001 or sr_w_b > 0.001:
				for ib in range(bevel_segs):
					var a0 := lerpf(PI, PI * 0.5, float(ib) / float(bevel_segs))
					var a1 := lerpf(PI, PI * 0.5, float(ib + 1) / float(bevel_segs))
					var x0a := top_x0_a + cos(a0) * sr_w_a
					var x1a := top_x0_a + cos(a1) * sr_w_a
					var x0b := top_x0_b + cos(a0) * sr_w_b
					var x1b := top_x0_b + cos(a1) * sr_w_b
					var n0 := Vector3(cos(a0), sin(a0), 0.0).normalized()
					var n1 := Vector3(cos(a1), sin(a1), 0.0).normalized()
					_st_smooth_quad(
						st_panels,
						Vector3(x0a, ya_w_sh + sin(a0) * sr_w_a, za), n0,
						Vector3(x1a, ya_w_sh + sin(a1) * sr_w_a, za), n1,
						Vector3(x1b, yb_w_sh + sin(a1) * sr_w_b, zb), n1,
						Vector3(x0b, yb_w_sh + sin(a0) * sr_w_b, zb), n0
					)
		else:
			_st_flat_quad(
				st_panels,
				Vector3(px0, ya_w, za),
				Vector3(px0, ya_w + panel_t, za),
				Vector3(px0, yb_w + panel_t, zb),
				Vector3(px0, yb_w, zb),
				Vector3(-1.0, 0.0, 0.0)
			)

		# East (+X) edge: full semicircular bullnose on outermost East edge, smooth shoulder + solid riser on bay step, crisp edge at prefab seam
		var ua_e_edge := clampf((bot_x1 - px_mid) / half_w, -1.0, 1.0)
		var ya_e := _roof_panel_y(rise, za, ua_e_edge)
		var yb_e := _roof_panel_y(rise, zb, ua_e_edge)
		if is_outer_e:
			var yca := ya_e + eave_r
			var ycb := yb_e + eave_r
			for ic in range(cap_segs):
				var a0 := lerpf(PI * 0.5, -PI * 0.5, float(ic) / float(cap_segs))
				var a1 := lerpf(PI * 0.5, -PI * 0.5, float(ic + 1) / float(cap_segs))
				var x0 := bot_x1 + cos(a0) * eave_r
				var x1 := bot_x1 + cos(a1) * eave_r
				var dy0 := sin(a0) * eave_r
				var dy1 := sin(a1) * eave_r
				var n0 := Vector3(cos(a0), sin(a0), 0.0).normalized()
				var n1 := Vector3(cos(a1), sin(a1), 0.0).normalized()
				_st_smooth_quad(
					st_panels,
					Vector3(x0, yca + dy0, za), n0,
					Vector3(x1, yca + dy1, za), n1,
					Vector3(x1, ycb + dy1, zb), n1,
					Vector3(x0, ycb + dy0, zb), n0
				)
		elif is_step_e:
			var ya_e_top := _roof_panel_y(rise, za, clampf((top_x1_a - px_mid) / half_w, -1.0, 1.0)) + panel_t
			var yb_e_top := _roof_panel_y(rise, zb, clampf((top_x1_b - px_mid) / half_w, -1.0, 1.0)) + panel_t
			var ya_e_sh := ya_e_top - sr_e_a
			var yb_e_sh := yb_e_top - sr_e_b
			_st_flat_quad(
				st_panels,
				Vector3(px1, yb_e, zb),
				Vector3(px1, yb_e_sh, zb),
				Vector3(px1, ya_e_sh, za),
				Vector3(px1, ya_e, za),
				Vector3(1.0, 0.0, 0.0)
			)
			if sr_e_a > 0.001 or sr_e_b > 0.001:
				for ib in range(bevel_segs):
					var a0 := lerpf(PI * 0.5, 0.0, float(ib) / float(bevel_segs))
					var a1 := lerpf(PI * 0.5, 0.0, float(ib + 1) / float(bevel_segs))
					var x0a := top_x1_a + cos(a0) * sr_e_a
					var x1a := top_x1_a + cos(a1) * sr_e_a
					var x0b := top_x1_b + cos(a0) * sr_e_b
					var x1b := top_x1_b + cos(a1) * sr_e_b
					var n0 := Vector3(cos(a0), sin(a0), 0.0).normalized()
					var n1 := Vector3(cos(a1), sin(a1), 0.0).normalized()
					_st_smooth_quad(
						st_panels,
						Vector3(x0a, ya_e_sh + sin(a0) * sr_e_a, za), n0,
						Vector3(x1a, ya_e_sh + sin(a1) * sr_e_a, za), n1,
						Vector3(x1b, yb_e_sh + sin(a1) * sr_e_b, zb), n1,
						Vector3(x0b, yb_e_sh + sin(a0) * sr_e_b, zb), n0
					)
		else:
			_st_flat_quad(
				st_panels,
				Vector3(px1, yb_e, zb),
				Vector3(px1, yb_e + panel_t, zb),
				Vector3(px1, ya_e + panel_t, za),
				Vector3(px1, ya_e, za),
				Vector3(1.0, 0.0, 0.0)
			)

	# Smooth semicircular rounded bullnose eave lips along South (-Z) and North (+Z) roof ends (bot_x0..bot_x1)
	var ye_s := _roof_panel_y(rise, roof_z0, 0.0)
	var ye_n := _roof_panel_y(rise, roof_z1, 0.0)
	var yc_s := ye_s + eave_r
	var yc_n := ye_n + eave_r
	for ic in range(cap_segs):
		var a0 := lerpf(PI * 0.5, -PI * 0.5, float(ic) / float(cap_segs))
		var a1 := lerpf(PI * 0.5, -PI * 0.5, float(ic + 1) / float(cap_segs))
		var dy0 := sin(a0) * eave_r
		var dy1 := sin(a1) * eave_r
		var dz0 := cos(a0) * eave_r
		var dz1 := cos(a1) * eave_r
		var n0_s := Vector3(0.0, sin(a0), -cos(a0)).normalized()
		var n1_s := Vector3(0.0, sin(a1), -cos(a1)).normalized()
		_st_smooth_quad(
			st_panels,
			Vector3(bot_x0, yc_s + dy0, roof_z0 - dz0), n0_s,
			Vector3(bot_x0, yc_s + dy1, roof_z0 - dz1), n1_s,
			Vector3(bot_x1, yc_s + dy1, roof_z0 - dz1), n1_s,
			Vector3(bot_x1, yc_s + dy0, roof_z0 - dz0), n0_s
		)
		var n0_n := Vector3(0.0, sin(a0), cos(a0)).normalized()
		var n1_n := Vector3(0.0, sin(a1), cos(a1)).normalized()
		_st_smooth_quad(
			st_panels,
			Vector3(bot_x1, yc_n + dy0, roof_z1 + dz0), n0_n,
			Vector3(bot_x1, yc_n + dy1, roof_z1 + dz1), n1_n,
			Vector3(bot_x0, yc_n + dy1, roof_z1 + dz1), n1_n,
			Vector3(bot_x0, yc_n + dy0, roof_z1 + dz0), n0_n
		)
		# Crisp flat semicircular side-end caps where bullnose meets an interior prefab section seam
		if not is_outer_w:
			_st_flat_quad(
				st_panels,
				Vector3(px0, yc_s, roof_z0),
				Vector3(px0, yc_s + dy0, roof_z0 - dz0),
				Vector3(px0, yc_s + dy1, roof_z0 - dz1),
				Vector3(px0, yc_s, roof_z0),
				Vector3(-1.0, 0.0, 0.0)
			)
			_st_flat_quad(
				st_panels,
				Vector3(px0, yc_n, roof_z1),
				Vector3(px0, yc_n + dy1, roof_z1 + dz1),
				Vector3(px0, yc_n + dy0, roof_z1 + dz0),
				Vector3(px0, yc_n, roof_z1),
				Vector3(-1.0, 0.0, 0.0)
			)
		if not is_outer_e:
			_st_flat_quad(
				st_panels,
				Vector3(px1, yc_s, roof_z0),
				Vector3(px1, yc_s + dy1, roof_z0 - dz1),
				Vector3(px1, yc_s + dy0, roof_z0 - dz0),
				Vector3(px1, yc_s, roof_z0),
				Vector3(1.0, 0.0, 0.0)
			)
			_st_flat_quad(
				st_panels,
				Vector3(px1, yc_n, roof_z1),
				Vector3(px1, yc_n + dy0, roof_z1 + dz0),
				Vector3(px1, yc_n + dy1, roof_z1 + dz1),
				Vector3(px1, yc_n, roof_z1),
				Vector3(1.0, 0.0, 0.0)
			)

	# Smooth quarter-sphere outer corners uniting outer W/E bullnose with N/S eave bullnose (zero sharp corners!)
	if is_outer_w:
		_add_bullnose_corner(st_panels, Vector3(bot_x0, yc_s, roof_z0), eave_r, -1.0, -1.0, cap_segs, bevel_segs)
		_add_bullnose_corner(st_panels, Vector3(bot_x0, yc_n, roof_z1), eave_r, -1.0, 1.0, cap_segs, bevel_segs)
	if is_outer_e:
		_add_bullnose_corner(st_panels, Vector3(bot_x1, yc_s, roof_z0), eave_r, 1.0, -1.0, cap_segs, bevel_segs)
		_add_bullnose_corner(st_panels, Vector3(bot_x1, yc_n, roof_z1), eave_r, 1.0, 1.0, cap_segs, bevel_segs)

	# Continuous opaque recessed EPDM compression gasket sealing every 3 cm prefab panel seam
	# from South bullnose tip to North bullnose tip (overlaps 4 mm into both adjacent panels
	# and wraps the full semicircular drip-edge curve so ZERO sky or sunlight ever leaks through!).
	if i < ROOF_PANEL_COUNT - 1 and (st_seals != null or st_barrier != null):
		var seam_x := slot_x1
		var s_x0 := seam_x - gap - 0.004
		var s_x1 := seam_x + gap + 0.004
		var seal_rec := 0.016
		for iz in range(z_segs):
			var za := lerpf(roof_z0, roof_z1, float(iz) / float(z_segs))
			var zb := lerpf(roof_z0, roof_z1, float(iz + 1) / float(z_segs))
			var y_l_a := _roof_panel_y(rise, za, 1.0)
			var y_r_a := _roof_panel_y(rise_next, za, -1.0)
			var y_l_b := _roof_panel_y(rise, zb, 1.0)
			var y_r_b := _roof_panel_y(rise_next, zb, -1.0)
			var ov_lo_a := maxf(y_l_a, y_r_a)
			var ov_hi_a := minf(y_l_a, y_r_a) + panel_t
			var ov_lo_b := maxf(y_l_b, y_r_b)
			var ov_hi_b := minf(y_l_b, y_r_b) + panel_t
			var rec_a := minf(seal_rec, maxf(0.005, (ov_hi_a - ov_lo_a) * 0.20))
			var rec_b := minf(seal_rec, maxf(0.005, (ov_hi_b - ov_lo_b) * 0.20))
			var ya_lo := ov_lo_a + rec_a
			var yb_lo := ov_lo_b + rec_b
			var ya_hi := ov_hi_a - rec_a
			var yb_hi := ov_hi_b - rec_b
			if st_seals != null:
				_st_flat_quad(
					st_seals,
					Vector3(s_x0, ya_lo, za),
					Vector3(s_x0, yb_lo, zb),
					Vector3(s_x1, yb_lo, zb),
					Vector3(s_x1, ya_lo, za),
					Vector3(0.0, -1.0, 0.0)
				)
				_st_flat_quad(
					st_seals,
					Vector3(s_x0, ya_hi, za),
					Vector3(s_x1, ya_hi, za),
					Vector3(s_x1, yb_hi, zb),
					Vector3(s_x0, yb_hi, zb),
					Vector3(0.0, 1.0, 0.0)
				)
			if st_barrier != null:
				var bm_a := (ov_lo_a + ov_hi_a) * 0.5
				var bm_b := (ov_lo_b + ov_hi_b) * 0.5
				_st_flat_quad(
					st_barrier,
					Vector3(seam_x - 0.08, bm_a, za),
					Vector3(seam_x + 0.08, bm_a, za),
					Vector3(seam_x + 0.08, bm_b, zb),
					Vector3(seam_x - 0.08, bm_b, zb),
					Vector3(0.0, 1.0, 0.0)
				)
				_st_flat_quad(
					st_barrier,
					Vector3(seam_x, minf(y_l_a, y_r_a) + 0.005, za),
					Vector3(seam_x, maxf(y_l_a, y_r_a) + panel_t - 0.005, za),
					Vector3(seam_x, maxf(y_l_b, y_r_b) + panel_t - 0.005, zb),
					Vector3(seam_x, minf(y_l_b, y_r_b) + 0.005, zb),
					Vector3(-1.0, 0.0, 0.0)
				)

		if st_seals != null:
			var seal_r := eave_r - seal_rec
			var y_s_c := maxf(_roof_panel_y(rise, roof_z0, 1.0), _roof_panel_y(rise_next, roof_z0, -1.0)) + eave_r
			var y_n_c := maxf(_roof_panel_y(rise, roof_z1, 1.0), _roof_panel_y(rise_next, roof_z1, -1.0)) + eave_r
			for ic in range(cap_segs):
				var a0 := lerpf(PI * 0.5, -PI * 0.5, float(ic) / float(cap_segs))
				var a1 := lerpf(PI * 0.5, -PI * 0.5, float(ic + 1) / float(cap_segs))
				var dy0 := sin(a0) * seal_r
				var dy1 := sin(a1) * seal_r
				var dz0 := cos(a0) * seal_r
				var dz1 := cos(a1) * seal_r
				var n0_s := Vector3(0.0, sin(a0), -cos(a0)).normalized()
				var n1_s := Vector3(0.0, sin(a1), -cos(a1)).normalized()
				_st_smooth_quad(
					st_seals,
					Vector3(s_x0, y_s_c + dy0, roof_z0 - dz0), n0_s,
					Vector3(s_x0, y_s_c + dy1, roof_z0 - dz1), n1_s,
					Vector3(s_x1, y_s_c + dy1, roof_z0 - dz1), n1_s,
					Vector3(s_x1, y_s_c + dy0, roof_z0 - dz0), n0_s
				)
				var n0_n := Vector3(0.0, sin(a0), cos(a0)).normalized()
				var n1_n := Vector3(0.0, sin(a1), cos(a1)).normalized()
				_st_smooth_quad(
					st_seals,
					Vector3(s_x1, y_n_c + dy0, roof_z1 + dz0), n0_n,
					Vector3(s_x1, y_n_c + dy1, roof_z1 + dz1), n1_n,
					Vector3(s_x0, y_n_c + dy1, roof_z1 + dz1), n1_n,
					Vector3(s_x0, y_n_c + dy0, roof_z1 + dz0), n0_n
				)

func _build_h2_roof(hab_root: Node3D, sliced_12: bool = false) -> Array[Node3D]:
	## Authentic CHAPEA roof: 24 narrow (~0.94 m / 3 ft) 3D-printed lavacrete arched panels
	## spanning north-south side-by-side with stepped bay heights, continuous recessed dark
	## joint seals, hidden double-sided photon-tight barrier liner, and seamless spandrels.
	## When sliced_12 == true (Block 2 H4/H5/H6, rotation.y = PI), builds 12 individually
	## toggleable 2-bay curved panels RoofPanel_00..RoofPanel_11 ordered World West -> World East!
	var root := Node3D.new()
	root.name = "H2_Roof"
	root.add_to_group("review_living")
	root.add_to_group("review_roof")
	hab_root.add_child(root)

	var t2 := WALL_T * 0.5
	var wx0 := H2_X0 - t2
	var wx1 := H2_X1 + t2
	var wz0 := H2_Z0 - t2
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var y_eave := LIVING_Y + LIVING_WALL_H
	var panel_t := 0.26
	var sk_bot := y_eave - 0.16
	var sk_top := y_eave + panel_t - 0.005

	var seal_mat := _mat(Color(0.20, 0.19, 0.19), 0.90)
	var barrier_mat := StandardMaterial3D.new()
	barrier_mat.albedo_color = Color(0.14, 0.13, 0.13)
	barrier_mat.roughness = 1.0
	barrier_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	if not sliced_12:
		var st_panels := SurfaceTool.new()
		st_panels.begin(Mesh.PRIMITIVE_TRIANGLES)
		var st_seals := SurfaceTool.new()
		st_seals.begin(Mesh.PRIMITIVE_TRIANGLES)
		var st_barrier := SurfaceTool.new()
		st_barrier.begin(Mesh.PRIMITIVE_TRIANGLES)

		for i in range(ROOF_PANEL_COUNT):
			_append_roof_bay_geometry(i, st_panels, st_seals, st_barrier)

		# Hidden perimeter double-layer eave drop-skirt inside SHELL_S/N/W/E wall thickness (blocks 100% of low sun/corner & night interior leaks)
		for z_sk_s: float in [wz0, H2_Z0 - 0.02]:
			_st_flat_quad(st_barrier, Vector3(wx0, sk_bot, z_sk_s), Vector3(wx0, sk_top, z_sk_s), Vector3(wx1, sk_top, z_sk_s), Vector3(wx1, sk_bot, z_sk_s), Vector3(0.0, 0.0, -1.0))
		for z_sk_n: float in [H2_Z1 + t2, H2_Z1 + 0.02]:
			_st_flat_quad(st_barrier, Vector3(wx1, sk_bot, z_sk_n), Vector3(wx1, sk_top, z_sk_n), Vector3(wx0, sk_top, z_sk_n), Vector3(wx0, sk_bot, z_sk_n), Vector3(0.0, 0.0, 1.0))
		_st_flat_quad(st_barrier, Vector3(wx0, sk_bot, wz0), Vector3(wx0, sk_top, wz0), Vector3(wx0, sk_top, H2_Z1 + t2), Vector3(wx0, sk_bot, H2_Z1 + t2), Vector3(-1.0, 0.0, 0.0))
		_st_flat_quad(st_barrier, Vector3(wx1, sk_bot, H2_Z1 + t2), Vector3(wx1, sk_top, H2_Z1 + t2), Vector3(wx1, sk_top, wz0), Vector3(wx1, sk_bot, wz0), Vector3(1.0, 0.0, 0.0))

		var mi_panels := MeshInstance3D.new()
		mi_panels.name = "RoofLavacretePanels"
		mi_panels.mesh = st_panels.commit()
		mi_panels.material_override = _ensure_roof_print_mat()
		mi_panels.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		mi_panels.extra_cull_margin = 6.0
		root.add_child(mi_panels)
		mi_panels.create_trimesh_collision()

		var mi_seals := MeshInstance3D.new()
		mi_seals.name = "RoofJointSeals"
		mi_seals.mesh = st_seals.commit()
		mi_seals.material_override = seal_mat
		mi_seals.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		mi_seals.extra_cull_margin = 6.0
		root.add_child(mi_seals)

		var mi_barrier := MeshInstance3D.new()
		mi_barrier.name = "RoofLightBarrier"
		mi_barrier.mesh = st_barrier.commit()
		mi_barrier.material_override = barrier_mat
		mi_barrier.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mi_barrier.extra_cull_margin = 6.0
		root.add_child(mi_barrier)
		return []

	# Sliced 12-panel Block 2 vaulted roof: RoofPanel_00 (World West, local bays 22..23) -> RoofPanel_11 (World East, local bays 0..1)
	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)
	var roof_mat := _ensure_roof_print_mat()
	var panels_out: Array[Node3D] = []
	for p in range(BLOCK2_ROOF_PANEL_COUNT):
		var i0 := (ROOF_PANEL_COUNT - 2) - 2 * p
		var i1 := i0 + 1
		var p_node := Node3D.new()
		p_node.name = "RoofPanel_%02d" % p
		root.add_child(p_node)

		var st_p := SurfaceTool.new()
		st_p.begin(Mesh.PRIMITIVE_TRIANGLES)
		var st_s := SurfaceTool.new()
		st_s.begin(Mesh.PRIMITIVE_TRIANGLES)
		var st_b := SurfaceTool.new()
		st_b.begin(Mesh.PRIMITIVE_TRIANGLES)

		_append_roof_bay_geometry(i0, st_p, st_s, st_b)
		_append_roof_bay_geometry(i1, st_p, st_s, st_b)

		# Local X slice of the perimeter drop-skirt for this 2-bay panel (completes full 100% perimeter seal at 12/12!)
		var x_sk0 := maxf(wx0, ox0 + float(i0) * pitch)
		var x_sk1 := minf(wx1, ox0 + float(i1 + 1) * pitch)
		for z_sk_s: float in [wz0, H2_Z0 - 0.02]:
			_st_flat_quad(st_b, Vector3(x_sk0, sk_bot, z_sk_s), Vector3(x_sk0, sk_top, z_sk_s), Vector3(x_sk1, sk_top, z_sk_s), Vector3(x_sk1, sk_bot, z_sk_s), Vector3(0.0, 0.0, -1.0))
		for z_sk_n: float in [H2_Z1 + t2, H2_Z1 + 0.02]:
			_st_flat_quad(st_b, Vector3(x_sk1, sk_bot, z_sk_n), Vector3(x_sk1, sk_top, z_sk_n), Vector3(x_sk0, sk_top, z_sk_n), Vector3(x_sk0, sk_bot, z_sk_n), Vector3(0.0, 0.0, 1.0))
		if i0 == 0:
			_st_flat_quad(st_b, Vector3(wx0, sk_bot, wz0), Vector3(wx0, sk_top, wz0), Vector3(wx0, sk_top, H2_Z1 + t2), Vector3(wx0, sk_bot, H2_Z1 + t2), Vector3(-1.0, 0.0, 0.0))
		if i1 == ROOF_PANEL_COUNT - 1:
			_st_flat_quad(st_b, Vector3(wx1, sk_bot, H2_Z1 + t2), Vector3(wx1, sk_top, H2_Z1 + t2), Vector3(wx1, sk_top, wz0), Vector3(wx1, sk_bot, wz0), Vector3(1.0, 0.0, 0.0))

		var mi_p := MeshInstance3D.new()
		mi_p.name = "Panels"
		mi_p.mesh = st_p.commit()
		mi_p.material_override = roof_mat
		mi_p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		mi_p.extra_cull_margin = 6.0
		mi_p.set_meta("no_batch", true)
		p_node.add_child(mi_p)
		mi_p.create_trimesh_collision()

		var mi_s := MeshInstance3D.new()
		mi_s.name = "Seals"
		mi_s.mesh = st_s.commit()
		mi_s.material_override = seal_mat
		mi_s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		mi_s.extra_cull_margin = 6.0
		mi_s.set_meta("no_batch", true)
		p_node.add_child(mi_s)

		var mi_b := MeshInstance3D.new()
		mi_b.name = "Barrier"
		mi_b.mesh = st_b.commit()
		mi_b.material_override = barrier_mat
		mi_b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mi_b.extra_cull_margin = 6.0
		mi_b.set_meta("no_batch", true)
		p_node.add_child(mi_b)

		panels_out.append(p_node)
	return panels_out

func get_roof_print_material() -> Material:
	## Shared CHAPEA ribbed lavacrete roof ShaderMaterial (identical across apron curing jigs, crane hoist, and seated roofs).
	return _ensure_roof_print_mat()

func get_block2_roof_panel_world_x(hab_index: int, panel_index: int) -> float:
	## Exact world X center of Block 2 RoofPanel_<panel_index> (0=World West .. 11=World East) on hab_index (0=H4, 1=H5, 2=H6).
	var hidx := clampi(hab_index, 0, BLOCK2_HAB_XS.size() - 1)
	var pidx := clampi(panel_index, 0, BLOCK2_ROOF_PANEL_COUNT - 1)
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var panel_w := (ox1 - ox0) / float(BLOCK2_ROOF_PANEL_COUNT)
	return float(BLOCK2_HAB_XS[hidx]) + ox0 + (float(pidx) + 0.5) * panel_w

func build_curved_roof_panel_mesh(panel_index: int = 0) -> ArrayMesh:
	## Returns a 1:1 curved 2-bay CHAPEA vaulted roof panel ArrayMesh matching RoofPanel_<panel_index>
	## on Block 2 habs (pre-rotated for Block 2 South-facing orientation, centered at local x=0, z=0, y_min=0)
	## for use on the West Casting Apron curing jigs and CON-ROOF-01 crane spreader bar!
	var pidx := clampi(panel_index, 0, BLOCK2_ROOF_PANEL_COUNT - 1)
	if _curved_roof_panel_meshes.has(pidx):
		return _curved_roof_panel_meshes[pidx] as ArrayMesh
	var i0 := (ROOF_PANEL_COUNT - 2) - 2 * pidx
	var i1 := i0 + 1
	var st_raw := SurfaceTool.new()
	st_raw.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_roof_bay_geometry(i0, st_raw, null, null)
	_append_roof_bay_geometry(i1, st_raw, null, null)
	var raw_mesh: ArrayMesh = st_raw.commit()
	if raw_mesh == null or raw_mesh.get_surface_count() == 0:
		return ArrayMesh.new()
	var arrays: Array = raw_mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var min_v := Vector3(INF, INF, INF)
	var max_v := Vector3(-INF, -INF, -INF)
	# Bake rot_y = PI ((x,y,z) -> (-x,y,-z), det=+1 preserves winding) so panel matches Block 2 world orientation at rot=0
	for vi in range(verts.size()):
		var v := verts[vi]
		var rv := Vector3(-v.x, v.y, -v.z)
		verts[vi] = rv
		min_v = min_v.min(rv)
		max_v = max_v.max(rv)
		if vi < norms.size():
			var n := norms[vi]
			norms[vi] = Vector3(-n.x, n.y, -n.z)
	var shift := Vector3(-(min_v.x + max_v.x) * 0.5, -min_v.y, -(min_v.z + max_v.z) * 0.5)
	for vi in range(verts.size()):
		verts[vi] += shift
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	var centered := ArrayMesh.new()
	centered.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_curved_roof_panel_meshes[pidx] = centered
	return centered

func _trim_csg_to_roof() -> void:
	## Subtract the vaulted exterior roof volume from _print_csg so every shell wall, interior
	## partition, rounded cove, and bullnose extends seamlessly from floor to ceiling with zero seam.
	if _print_csg == null:
		return
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var oz0 := H2_Z0 - WALL_T
	var oz1 := H2_Z1 + WALL_T
	var y_eave := LIVING_Y + LIVING_WALL_H
	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)

	# Group contiguous roof panels that share the same arch rise into X zones
	var zones: Array = []
	for i in range(ROOF_PANEL_COUNT):
		var sx0 := ox0 + float(i) * pitch
		var sx1 := sx0 + pitch
		var rise := _roof_panel_rise((sx0 + sx1) * 0.5)
		if zones.size() > 0 and is_equal_approx(float(zones[-1]["rise"]), rise):
			zones[-1]["x1"] = sx1
		else:
			zones.append({"x0": sx0, "x1": sx1, "rise": rise})

	var z_segs := 40
	var y_embed := 0.04 # tuck wall tops 4 cm into the 24 cm thick roof slab (zero gaps, zero poke-through)
	var y_top := y_eave + ROOF_WALL_EXTRA_H + 0.50
	var mat := _ensure_print_mat()

	for zi in range(zones.size()):
		var z0_x: float = float(zones[zi]["x0"])
		var z1_x: float = float(zones[zi]["x1"])
		var rise: float = float(zones[zi]["rise"])
		# Extend outer zones past shell corners; overlap higher zone 5 mm into lower neighbor to avoid CSG slivers
		if zi == 0:
			z0_x = ox0 - 0.50
		elif rise > float(zones[zi - 1]["rise"]):
			z0_x -= 0.005
		if zi == zones.size() - 1:
			z1_x = ox1 + 0.50
		elif rise > float(zones[zi + 1]["rise"]):
			z1_x += 0.005

		var pts := PackedVector2Array()
		pts.append(Vector2(oz0 - 0.50, y_eave + y_embed))
		for iz in range(z_segs + 1):
			var zz := lerpf(oz0, oz1, float(iz) / float(z_segs))
			var yy := _roof_panel_y(rise, zz, 0.0) + y_embed
			pts.append(Vector2(zz, yy))
		pts.append(Vector2(oz1 + 0.50, y_eave + y_embed))
		pts.append(Vector2(oz1 + 0.50, y_top))
		pts.append(Vector2(oz0 - 0.50, y_top))

		var cutter := CSGPolygon3D.new()
		cutter.operation = CSGShape3D.OPERATION_SUBTRACTION
		cutter.mode = CSGPolygon3D.MODE_DEPTH
		cutter.polygon = pts
		cutter.depth = z1_x - z0_x
		cutter.rotation.y = -PI * 0.5 # local +X -> world +Z, local +Y -> world +Y, local -Z -> world +X
		cutter.position = Vector3(z0_x, 0.0, 0.0)
		cutter.material = mat
		_print_csg.add_child(cutter)

func _cut_csg_tunnel_portals(has_west_tunnel: bool, has_east_tunnel: bool) -> void:
	## Subtract basement tunnel portal openings through SHELL_W and/or SHELL_E
	if _print_csg == null:
		return
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	var t2 := WALL_T * 0.5
	var mat := _ensure_print_mat()
	if has_west_tunnel:
		var cut_w := CSGBox3D.new()
		cut_w.operation = CSGShape3D.OPERATION_SUBTRACTION
		cut_w.size = Vector3(WALL_T + 0.16, TUNNEL_DOOR_H, TUNNEL_DOOR_W)
		cut_w.position = Vector3(H2_X0 - t2, basement_top + TUNNEL_DOOR_H * 0.5, 0.0)
		cut_w.material = mat
		_print_csg.add_child(cut_w)
	if has_east_tunnel:
		var cut_e := CSGBox3D.new()
		cut_e.operation = CSGShape3D.OPERATION_SUBTRACTION
		cut_e.size = Vector3(WALL_T + 0.16, TUNNEL_DOOR_H, TUNNEL_DOOR_W)
		cut_e.position = Vector3(H2_X1 + t2, basement_top + TUNNEL_DOOR_H * 0.5, 0.0)
		cut_e.material = mat
		_print_csg.add_child(cut_e)

func _build_tunnel(
	x0: float,
	x1: float,
	tunnel_name: String,
	label_text: String,
	west_hab: String = "",
	east_hab: String = "",
	z_center: float = 0.0,
	west_door_key: String = "tunnel_e",
	east_door_key: String = "tunnel_w",
	parent_node: Node3D = null
) -> Node3D:
	## Subterranean circular tunnel with a flat concrete floor and prefabbed Martian concrete brick walls
	var root := Node3D.new()
	root.name = tunnel_name
	root.position = Vector3(0.0, 0.0, z_center)
	root.add_to_group("review_basement")
	(parent_node if parent_node != null else self).add_child(root)

	var yc := TUNNEL_Y_C
	var r_in := TUNNEL_R_IN
	var r_out := TUNNEL_R_OUT
	var y_floor := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m, flush with basement spinal hallway
	var dy_floor := y_floor - yc
	var half_chord := sqrt(maxf(0.01, r_in * r_in - dy_floor * dy_floor))
	var a_start := atan2(dy_floor, half_chord)
	var a_end := PI - a_start

	var x_segs := 16
	var a_segs := 32
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Circular brick barrel (inner vault + solid outer shell); embed 2 cm into each hab's
	# 3D-printed exterior wall so the printed shell itself forms the tunnel end caps with zero seam.
	var bx0 := x0 - 0.02
	var bx1 := x1 + 0.02
	for ix in range(x_segs):
		var xa := lerpf(bx0, bx1, float(ix) / float(x_segs))
		var xb := lerpf(bx0, bx1, float(ix + 1) / float(x_segs))
		for ia in range(a_segs):
			var aa := lerpf(a_start, a_end, float(ia) / float(a_segs))
			var ab := lerpf(a_start, a_end, float(ia + 1) / float(a_segs))
			var ca := cos(aa)
			var sa := sin(aa)
			var cb := cos(ab)
			var sb := sin(ab)

			var na := Vector3(0.0, -sa, -ca)
			var nb := Vector3(0.0, -sb, -cb)
			# Inner circular brick lining (normals point inward)
			_st_smooth_quad(
				st,
				Vector3(xa, yc + r_in * sa, r_in * ca), na,
				Vector3(xb, yc + r_in * sa, r_in * ca), na,
				Vector3(xb, yc + r_in * sb, r_in * cb), nb,
				Vector3(xa, yc + r_in * sb, r_in * cb), nb
			)
			# Outer photon-tight shell (normals point outward)
			_st_smooth_quad(
				st,
				Vector3(xa, yc + r_out * sa, r_out * ca), -na,
				Vector3(xa, yc + r_out * sb, r_out * cb), -nb,
				Vector3(xb, yc + r_out * sb, r_out * cb), -nb,
				Vector3(xb, yc + r_out * sa, r_out * ca), -na
			)

	var mi_barrel := MeshInstance3D.new()
	mi_barrel.name = "TunnelBrickBarrel"
	mi_barrel.mesh = st.commit()
	mi_barrel.material_override = _ensure_tunnel_brick_mat(z_center)
	mi_barrel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	root.add_child(mi_barrel)
	mi_barrel.create_trimesh_collision()

	# Flat poured concrete floor extending flush into both hab shell door thresholds
	_floor(root, x0 - WALL_T * 0.5, x1 + WALL_T * 0.5, -half_chord - 0.14, half_chord + 0.14, BASEMENT_Y, SPINE_FLOOR_COL, 2)

	# Concrete curb toe-kicks + full multi-line industrial utility chases tucked into both curved haunches
	# (strictly outside |z| >= 0.84 m so full 1.48 m walking floor & 2.34 m center headroom remain 100% clear!)
	var t_len := x1 - x0
	var t_mid := (x0 + x1) * 0.5
	var curb_col := Color(0.32, 0.31, 0.30)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(t_len, 0.12, 0.10), curb_col, Vector3(t_mid, y_floor + 0.06, side * (half_chord - 0.03)), root, 1.0, true)

	var bus_charcoal_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.23))
	var bus_warn_m := _pbr_mat("powdercoat", Color(0.84, 0.58, 0.14))
	var fiber_yel_m := _pbr_mat("powdercoat", Color(0.90, 0.76, 0.12))
	var gly_sup_m := _pbr_mat("powdercoat", Color(0.18, 0.46, 0.76)) # 50 mm propylene-glycol supply (blue)
	var gly_ret_m := _pbr_mat("powdercoat", Color(0.74, 0.34, 0.20)) # 50 mm propylene-glycol return (terracotta)
	var pot_steel_m := _pbr_mat("brushed_steel", Color(0.74, 0.78, 0.82)) # 32 mm stainless potable supply
	var gw_slate_m := _pbr_mat("powdercoat", Color(0.28, 0.40, 0.52)) # 40 mm greywater return
	var clamp_m := _pbr_mat("brushed_steel", Color(0.34, 0.37, 0.41))
	var brass_v_m := _pbr_mat("brushed_brass", Color(0.76, 0.58, 0.24))
	var valve_red_m := _pbr_mat("powdercoat", Color(0.78, 0.18, 0.16))

	# South haunch (z < 0): Armored 120V/208V Power Busway + Safety-Yellow Fiber-Optic SCADA/DTN Trunk Conduit
	_prop_pbr_box(Vector3(t_len, 0.085, 0.11), bus_charcoal_m, Vector3(t_mid, y_floor + 0.24, -0.96), root, false, true)
	_prop_cyl(0.022, 0.022, t_len, fiber_yel_m, Vector3(t_mid, y_floor + 0.43, -1.06), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)

	# North haunch (z > 0): 4-Pipe Thermal & Water Chase (Glycol Supply/Return + Potable + Greywater)
	var north_pipes: Array = [
		[0.64, 1.14, 0.032, gly_sup_m],  # 50 mm insulated propylene-glycol supply (blue)
		[0.50, 1.10, 0.032, gly_ret_m],  # 50 mm insulated propylene-glycol return (terracotta)
		[0.36, 1.03, 0.022, pot_steel_m], # 32 mm stainless potable supply
		[0.23, 0.95, 0.026, gw_slate_m],  # 40 mm slate-blue greywater return
	]
	for np: Array in north_pipes:
		var py: float = y_floor + float(np[0])
		var pz: float = float(np[1])
		var pr: float = float(np[2])
		var pm: Material = np[3]
		_prop_cyl(pr, pr, t_len, pm, Vector3(t_mid, py, pz), root, Vector3(0.0, 0.0, PI * 0.5), false, 14)

	# Bolted steel wall-mount pipe/busway brackets & voltage warning collars every ~1.25 m
	var num_br := maxi(2, int(round(t_len / 1.25)))
	for bi in range(1, num_br):
		var bx := lerpf(x0, x1, float(bi) / float(num_br))
		_prop_pbr_box(Vector3(0.045, 0.34, 0.16), clamp_m, Vector3(bx, y_floor + 0.32, -1.03), root, false, false)
		_prop_pbr_box(Vector3(0.06, 0.092, 0.118), bus_warn_m, Vector3(bx, y_floor + 0.24, -0.96), root, false, false)
		_prop_pbr_box(Vector3(0.045, 0.54, 0.22), clamp_m, Vector3(bx, y_floor + 0.44, 1.08), root, false, false)

	# Bulkhead Pressure Fire-Stop Glands & Isolation Handwheel Valves flanking both tunnel pressure hatches
	var wheel_torus := TorusMesh.new()
	wheel_torus.inner_radius = 0.038
	wheel_torus.outer_radius = 0.056
	wheel_torus.rings = 14
	wheel_torus.ring_segments = 10
	for end_x: float in [x0 + 0.18, x1 - 0.18]:
		var inward_x := 1.0 if end_x < t_mid else -1.0
		# Heavy bolted steel pressure fire-stop gland plates sealing busway & pipes into hab bulkheads
		_prop_pbr_box(Vector3(0.08, 0.38, 0.24), clamp_m, Vector3(end_x - inward_x * 0.12, y_floor + 0.33, -1.02), root, false, false)
		_prop_pbr_box(Vector3(0.08, 0.58, 0.30), clamp_m, Vector3(end_x - inward_x * 0.12, y_floor + 0.44, 1.06), root, false, false)
		# Bulkhead isolation handwheel valves on each North-haunch fluid line (pointing inward -Z)
		var vx := end_x + inward_x * 0.16
		for vi in range(north_pipes.size()):
			var np: Array = north_pipes[vi]
			var vy: float = y_floor + float(np[0])
			var vz: float = float(np[1])
			var vr: float = float(np[2])
			_prop_cyl(vr + 0.014, vr + 0.014, 0.08, brass_v_m, Vector3(vx, vy, vz), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
			_prop_cyl(0.011, 0.011, 0.08, brass_v_m, Vector3(vx, vy, vz - 0.045), root, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
			_prop_mesh(wheel_torus, valve_red_m if vi < 2 else gly_sup_m, Vector3(vx, vy, vz - 0.085), root, Vector3(PI * 0.5, 0.0, 0.0), false)

	# Overhead crown industrial LED strip fixtures + switchless motion-activated controller (default OFF)
	# Block 2 tunnels (|z_center| > 0.5) use non-shadow fixtures to preserve <= 24 shadow omnis budget.
	var crown_y := yc + r_in - 0.045
	var tunnel_warm := Color(1.0, 0.92, 0.80)
	var use_nonshadow := absf(z_center) > 0.5
	var fx_tw := _make_tunnel_nonshadow_fixture(root, Vector3(lerpf(x0, x1, 0.30), crown_y, 0.0), Vector2(1.05, 0.24), tunnel_warm) if use_nonshadow else _ceiling_panel_fixture(root, Vector3(lerpf(x0, x1, 0.30), crown_y, 0.0), Vector2(1.05, 0.24), 1.05, 7.5, tunnel_warm)
	var fx_te := _make_tunnel_nonshadow_fixture(root, Vector3(lerpf(x0, x1, 0.70), crown_y, 0.0), Vector2(1.05, 0.24), tunnel_warm) if use_nonshadow else _ceiling_panel_fixture(root, Vector3(lerpf(x0, x1, 0.70), crown_y, 0.0), Vector2(1.05, 0.24), 1.05, 7.5, tunnel_warm)
	var base_tw_e: float = (fx_tw["light"] as Light3D).light_energy
	var base_te_e: float = (fx_te["light"] as Light3D).light_energy
	var tun_dim_entries: Array[Dictionary] = []
	for tfx: Dictionary in [fx_tw, fx_te]:
		var tl: Light3D = tfx["light"] as Light3D
		var tdiffs: Array[Dictionary] = []
		for d in tfx["diffusers"]:
			if d is MeshInstance3D:
				(d as MeshInstance3D).set_meta("no_batch", true)
				if (d as MeshInstance3D).material_override is StandardMaterial3D:
					var dm := (d as MeshInstance3D).material_override as StandardMaterial3D
					tdiffs.append({"mat": dm, "base_emission": dm.emission_energy_multiplier})
		tun_dim_entries.append({
			"light": tl,
			"base_energy": tl.light_energy if tl != null else 0.0,
			"diffusers": tdiffs,
		})
	# Bounded inside tunnel outer barrel (r_out=1.50 m, crown -0.16 m vs Martian surface -0.02 m) and 20 cm
	# shy of adjacent hab interiors (x0-0.30 / x1+0.30), while keeping every inner brick/floor/end-wall vertex
	# (r_in=1.32 m, floor=-2.68 m, crown=-0.34 m, ends x0/x1) strictly inside the full-strength inner box
	# (half_extent - blend_distance 0.06 m) so the curved wall equators & crown never drop into dark bands.
	var amb_tunnel := _add_ambient_probe(
		root,
		"Amb_" + tunnel_name,
		x0 - 0.10,
		x1 + 0.10,
		y_floor - 0.10,
		yc + r_in + 0.10,
		-(r_in + 0.14),
		r_in + 0.14,
		tunnel_warm
	)
	var z_tunnel := _register_ambient_zone(
		[amb_tunnel],
		[
			[fx_tw["light"], 1.0, base_tw_e],
			[fx_te["light"], 1.0, base_te_e],
		],
		0.24,
		1.0,
		true,
		tunnel_name,
		"tunnel"
	)
	const TUNNEL_SPILL := 0.50
	if not west_hab.is_empty():
		var z_west := get_ambient_zone(west_hab, "basement_spine")
		var d_west: Node = (_hab_doors.get(west_hab, {}) as Dictionary).get(west_door_key, null)
		if not z_west.is_empty() and d_west != null:
			_add_spill_link(z_tunnel, z_west, d_west, "slide", TUNNEL_SPILL)
			if d_west.has_signal("openness_changed"):
				var cb := Callable(self, "_on_door_openness_changed")
				if not d_west.is_connected("openness_changed", cb):
					d_west.connect("openness_changed", cb)
	if not east_hab.is_empty():
		var z_east := get_ambient_zone(east_hab, "basement_spine")
		var d_east: Node = (_hab_doors.get(east_hab, {}) as Dictionary).get(east_door_key, null)
		if not z_east.is_empty() and d_east != null:
			_add_spill_link(z_tunnel, z_east, d_east, "slide", TUNNEL_SPILL)
			if d_east.has_signal("openness_changed"):
				var cb := Callable(self, "_on_door_openness_changed")
				if not d_east.is_connected("openness_changed", cb):
					d_east.connect("openness_changed", cb)

	var motion: Node3D = TunnelMotionLightScript.new()
	motion.name = "TunnelMotionLight"
	root.add_child(motion)
	# Tight doorframe inset (0.38 m vs player capsule r=0.35 m): stays strictly OFF while walking in the
	# basement spine or standing at the threshold, and ignites immediately (~3 cm) past the doorframe.
	motion.call("setup", x0 + TUNNEL_TRIGGER_INSET, x1 - TUNNEL_TRIGGER_INSET, y_floor, crown_y, 1.20, [fx_tw, fx_te], null, 0.24)
	_tunnel_motions.append({"motion": motion, "fixtures": tun_dim_entries})
	motion.connect("state_changed", Callable(self, "_on_tunnel_motion_changed"))
	_apply_night_dimming()
	_batch_static_boxes(root)
	return root

func _st_oriented_quad(
	st: SurfaceTool,
	p0: Vector3, n0: Vector3,
	p1: Vector3, n1: Vector3,
	p2: Vector3, n2: Vector3,
	p3: Vector3, n3: Vector3
) -> void:
	## Emit a smooth quad guaranteed to face along the averaged target normal n_avg (CW front-face winding).
	var n_avg := (n0 + n1 + n2 + n3).normalized()
	if (p1 - p0).cross(p2 - p0).dot(n_avg) > 0.0:
		_st_smooth_quad(st, p0, n0, p3, n3, p2, n2, p1, n1)
	else:
		_st_smooth_quad(st, p0, n0, p1, n1, p2, n2, p3, n3)

func _append_mitered_barrel_ew(
	st: SurfaceTool,
	x0: float,
	x1: float,
	z_c: float,
	x_mid: float,
	open_north: bool,
	open_south: bool,
	yc: float,
	r_in: float,
	r_out: float,
	a_start: float,
	a_end: float,
	x_segs_side: int = 8,
	a_segs: int = 32
) -> void:
	## Circular brick E-W barrel along z = z_c with exact 45-deg analytical groin-vault miters
	## at x = x_mid wherever open_north (+Z) and/or open_south (-Z) perpendicular barrels branch off.
	for ia in range(a_segs):
		var aa := lerpf(a_start, a_end, float(ia) / float(a_segs))
		var ab := lerpf(a_start, a_end, float(ia + 1) / float(a_segs))
		var ca := cos(aa)
		var sa := sin(aa)
		var cb := cos(ab)
		var sb := sin(ab)
		var mid_cos := (ca + cb) * 0.5
		var is_branch_side := (open_north and mid_cos > 0.0) or (open_south and mid_cos < 0.0)
		var na_in := Vector3(0.0, -sa, -ca)
		var nb_in := Vector3(0.0, -sb, -cb)

		for shell_pass in range(2):
			var r := r_in if shell_pass == 0 else r_out
			var na := na_in if shell_pass == 0 else -na_in
			var nb := nb_in if shell_pass == 0 else -nb_in
			var ya := yc + r * sa
			var yb := yc + r * sb
			var za := z_c + r * ca
			var zb := z_c + r * cb
			if not is_branch_side:
				var segs := x_segs_side * 2
				for ix in range(segs):
					var xa := lerpf(x0, x1, float(ix) / float(segs))
					var xb := lerpf(x0, x1, float(ix + 1) / float(segs))
					_st_oriented_quad(
						st,
						Vector3(xa, ya, za), na,
						Vector3(xb, ya, za), na,
						Vector3(xb, yb, zb), nb,
						Vector3(xa, yb, zb), nb
					)
			else:
				var cut_a := absf(r * ca)
				var cut_b := absf(r * cb)
				# West wing: x0 -> x_mid - |dz|
				for ix in range(x_segs_side):
					var t0 := float(ix) / float(x_segs_side)
					var t1 := float(ix + 1) / float(x_segs_side)
					var xa0 := lerpf(x0, x_mid - cut_a, t0)
					var xa1 := lerpf(x0, x_mid - cut_a, t1)
					var xb0 := lerpf(x0, x_mid - cut_b, t0)
					var xb1 := lerpf(x0, x_mid - cut_b, t1)
					_st_oriented_quad(
						st,
						Vector3(xa0, ya, za), na,
						Vector3(xa1, ya, za), na,
						Vector3(xb1, yb, zb), nb,
						Vector3(xb0, yb, zb), nb
					)
				# East wing: x_mid + |dz| -> x1
				for ix in range(x_segs_side):
					var t0 := float(ix) / float(x_segs_side)
					var t1 := float(ix + 1) / float(x_segs_side)
					var xa0 := lerpf(x_mid + cut_a, x1, t0)
					var xa1 := lerpf(x_mid + cut_a, x1, t1)
					var xb0 := lerpf(x_mid + cut_b, x1, t0)
					var xb1 := lerpf(x_mid + cut_b, x1, t1)
					_st_oriented_quad(
						st,
						Vector3(xa0, ya, za), na,
						Vector3(xa1, ya, za), na,
						Vector3(xb1, yb, zb), nb,
						Vector3(xb0, yb, zb), nb
					)

func _append_mitered_barrel_ns(
	st: SurfaceTool,
	x_c: float,
	z0: float,
	z1: float,
	miter_south: bool,
	miter_north: bool,
	yc: float,
	r_in: float,
	r_out: float,
	a_start: float,
	a_end: float,
	z_segs: int = 10,
	a_segs: int = 32
) -> void:
	## Circular brick N-S barrel along x = x_c from z0 -> z1 with exact 45-deg groin-vault miters
	## at z0 (when miter_south) and/or z1 (when miter_north).
	for ia in range(a_segs):
		var aa := lerpf(a_start, a_end, float(ia) / float(a_segs))
		var ab := lerpf(a_start, a_end, float(ia + 1) / float(a_segs))
		var ca := cos(aa)
		var sa := sin(aa)
		var cb := cos(ab)
		var sb := sin(ab)
		var na_in := Vector3(-ca, -sa, 0.0)
		var nb_in := Vector3(-cb, -sb, 0.0)

		for shell_pass in range(2):
			var r := r_in if shell_pass == 0 else r_out
			var na := na_in if shell_pass == 0 else -na_in
			var nb := nb_in if shell_pass == 0 else -nb_in
			var xa := x_c + r * ca
			var xb := x_c + r * cb
			var ya := yc + r * sa
			var yb := yc + r * sb
			var cut_a := absf(r * ca)
			var cut_b := absf(r * cb)
			var za_min := (z0 + cut_a) if miter_south else z0
			var zb_min := (z0 + cut_b) if miter_south else z0
			var za_max := (z1 - cut_a) if miter_north else z1
			var zb_max := (z1 - cut_b) if miter_north else z1

			for iz in range(z_segs):
				var t0 := float(iz) / float(z_segs)
				var t1 := float(iz + 1) / float(z_segs)
				var za0 := lerpf(za_min, za_max, t0)
				var za1 := lerpf(za_min, za_max, t1)
				var zb0 := lerpf(zb_min, zb_max, t0)
				var zb1 := lerpf(zb_min, zb_max, t1)
				_st_oriented_quad(
					st,
					Vector3(xa, ya, za0), na,
					Vector3(xa, ya, za1), na,
					Vector3(xb, yb, zb1), nb,
					Vector3(xb, yb, zb0), nb
				)

func _build_expansion_bulkhead(
	parent: Node3D,
	pos: Vector3,
	yaw: float,
	code_text: String,
	title_text: String,
	node_name: String,
	with_valves: bool = true
) -> Node3D:
	## Bolted slate-titanium pressure expansion bulkhead sealing a circular Martian-brick tunnel end.
	## Local +Z faces inward toward the tunnel interior; solid Layer-1 collider blocks walk-through.
	var bk := Node3D.new()
	bk.name = node_name
	bk.position = pos
	bk.rotation.y = yaw
	parent.add_child(bk)

	var plate_m := _pbr_mat("powdercoat", Color(0.24, 0.27, 0.31))
	var door_m := _pbr_mat("brushed_steel", Color(0.38, 0.42, 0.46))
	var frame_m := _pbr_mat("powdercoat", Color(0.16, 0.18, 0.21))
	var bolt_m := _pbr_mat("brushed_steel", Color(0.72, 0.75, 0.79))
	var hazard_m := _pbr_mat("powdercoat", Color(0.84, 0.58, 0.14))
	var brass_m := _pbr_mat("brushed_brass", Color(0.76, 0.58, 0.24))
	var valve_red_m := _pbr_mat("powdercoat", Color(0.78, 0.18, 0.16))

	# Full solid pressure bulkhead plate (seals entire r_in=1.32 m circular bore with Layer-1 collider)
	_prop_pbr_box(Vector3(2.86, 2.48, 0.22), plate_m, Vector3(0.0, 1.24, -0.08), bk, true, true)
	# Recessed welded hatch door leaf + perimeter flange collar + horizontal stiffener ribs
	_prop_pbr_box(Vector3(1.56, 2.16, 0.08), frame_m, Vector3(0.0, 1.08, 0.05), bk, false, true)
	_prop_pbr_box(Vector3(1.32, 1.98, 0.09), door_m, Vector3(0.0, 1.06, 0.07), bk, false, true)
	for ry: float in [0.46, 1.06, 1.66]:
		_prop_pbr_box(Vector3(1.24, 0.055, 0.03), frame_m, Vector3(0.0, ry, 0.125), bk, false, false)
	# Safety-yellow hazard threshold kick-strip
	_prop_pbr_box(Vector3(1.66, 0.09, 0.04), hazard_m, Vector3(0.0, 0.045, 0.11), bk, false, false)
	# Perimeter stainless hex-bolt ring (14 heavy structural bolts locking bulkhead to brick arch)
	for bx: float in [-0.72, -0.36, 0.0, 0.36, 0.72]:
		_prop_cyl(0.022, 0.022, 0.036, bolt_m, Vector3(bx, 2.08, 0.10), bk, Vector3(PI * 0.5, 0.0, 0.0), false, 6)
	for by: float in [0.24, 0.68, 1.12, 1.56, 1.96]:
		for sx: float in [-0.72, 0.72]:
			_prop_cyl(0.022, 0.022, 0.036, bolt_m, Vector3(sx, by, 0.10), bk, Vector3(PI * 0.5, 0.0, 0.0), false, 6)
	# Central heavy dogging handwheel on the pressure bulkhead leaf
	var dog_wheel := TorusMesh.new()
	dog_wheel.inner_radius = 0.085
	dog_wheel.outer_radius = 0.115
	dog_wheel.rings = 16
	dog_wheel.ring_segments = 10
	_prop_cyl(0.026, 0.026, 0.10, brass_m, Vector3(0.32, 1.06, 0.15), bk, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_prop_mesh(dog_wheel, valve_red_m, Vector3(0.32, 1.06, 0.195), bk, Vector3(PI * 0.5, 0.0, 0.0), false)

	# Flanking red/brass isolation handwheel valves + fire-stop glands
	if with_valves:
		var small_wheel := TorusMesh.new()
		small_wheel.inner_radius = 0.036
		small_wheel.outer_radius = 0.054
		small_wheel.rings = 14
		small_wheel.ring_segments = 10
		for sx: float in [-0.94, 0.94]:
			_prop_pbr_box(Vector3(0.18, 0.54, 0.08), frame_m, Vector3(sx, 0.56, 0.06), bk, false, false)
			for vy: float in [0.42, 0.68]:
				_prop_cyl(0.020, 0.020, 0.10, brass_m, Vector3(sx, vy, 0.12), bk, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
				_prop_mesh(small_wheel, valve_red_m if vy > 0.55 else brass_m, Vector3(sx, vy, 0.17), bk, Vector3(PI * 0.5, 0.0, 0.0), false)

	# Crisp anodized industrial placard mounted centered at eye height (y = 1.44 m)
	_prop_pbr_box(Vector3(1.16, 0.34, 0.026), frame_m, Vector3(0.0, 1.44, 0.13), bk, false, false)
	_prop_pbr_box(Vector3(1.12, 0.036, 0.030), hazard_m, Vector3(0.0, 1.59, 0.132), bk, false, false)
	var lbl := Label3D.new()
	lbl.name = "BulkheadPlacard"
	lbl.text = "%s\n%s" % [code_text, title_text]
	lbl.font_size = 30
	lbl.pixel_size = 0.0017
	lbl.modulate = Color(0.95, 0.96, 0.97)
	lbl.outline_size = 3
	lbl.outline_modulate = Color(0.05, 0.06, 0.08)
	lbl.position = Vector3(0.0, 1.43, 0.148)
	bk.add_child(lbl)
	return bk

func _make_tunnel_nonshadow_fixture(parent: Node3D, pos: Vector3, size_xz: Vector2, col: Color) -> Dictionary:
	## Non-shadow-casting motion-activated tunnel ceiling LED fixture (0 shadow atlas cost, strictly <= 24 budget).
	var fx := _ceiling_panel_fixture(parent, pos, size_xz, 0.95, 4.6, col)
	var tl: Light3D = fx["light"] as Light3D
	if tl != null:
		tl.shadow_enabled = false
		tl.distance_fade_enabled = true
		tl.distance_fade_begin = 14.0
		tl.distance_fade_length = 3.0
		tl.distance_fade_shadow = 19.0
	return fx

func _register_tunnel_motion_fixtures(fx_list: Array) -> Array[Dictionary]:
	var entries: Array[Dictionary] = []
	for tfx in fx_list:
		if not (tfx is Dictionary):
			continue
		var tl: Light3D = tfx["light"] as Light3D
		var tdiffs: Array[Dictionary] = []
		for d in tfx["diffusers"]:
			if d is MeshInstance3D:
				(d as MeshInstance3D).set_meta("no_batch", true)
				if (d as MeshInstance3D).material_override is StandardMaterial3D:
					var dm := (d as MeshInstance3D).material_override as StandardMaterial3D
					tdiffs.append({"mat": dm, "base_emission": dm.emission_energy_multiplier})
		entries.append({
			"light": tl,
			"base_energy": tl.light_energy if tl != null else 0.0,
			"diffusers": tdiffs,
		})
	return entries

func _build_east_tjunction_stub(
	x0: float,
	x1: float,
	z_c: float,
	tunnel_name: String,
	west_hab: String,
	has_north_stub: bool,
	open_south_branch: bool,
	parent_node: Node3D,
	west_door_key: String = "tunnel_e"
) -> Node3D:
	## Standard 7.40 m sintered Martian-brick East tunnel stub + vaulted 90-deg T-junction chamber
	## centered at x_mid = (x0 + x1) * 0.5 (+45.0 m). Used on Sol 1 for H3 East (z_c = 0.0) and
	## mirrored at z_c = +30.0 for Block 2 H6 East (with open_south_branch = true for Tunnel_NS_45).
	var root := Node3D.new()
	root.name = tunnel_name
	root.add_to_group("review_basement")
	parent_node.add_child(root)

	var yc := TUNNEL_Y_C
	var r_in := TUNNEL_R_IN
	var r_out := TUNNEL_R_OUT
	var y_floor := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m
	var dy_floor := y_floor - yc
	var half_chord := sqrt(maxf(0.01, r_in * r_in - dy_floor * dy_floor))
	var a_start := atan2(dy_floor, half_chord)
	var a_end := PI - a_start
	var x_mid := (x0 + x1) * 0.5 # +45.00 m
	var z_north_end := z_c + 2.60

	# 1. Exact Roman groin-vaulted circular Martian-brick E-W barrel + perpendicular North stub
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_mitered_barrel_ew(st, x0 - 0.02, x1 + 0.02, z_c, x_mid, has_north_stub, open_south_branch, yc, r_in, r_out, a_start, a_end, 8, 32)
	if has_north_stub:
		_append_mitered_barrel_ns(st, x_mid, z_c, z_north_end + 0.02, true, false, yc, r_in, r_out, a_start, a_end, 6, 32)

	var mi_barrel := MeshInstance3D.new()
	mi_barrel.name = "TunnelBrickBarrel"
	mi_barrel.mesh = st.commit()
	mi_barrel.material_override = _ensure_tunnel_brick_mat(z_c)
	mi_barrel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	root.add_child(mi_barrel)
	mi_barrel.create_trimesh_collision()

	# 2. Poured concrete floor extending seamlessly across E-W bore and 90-deg North T-junction stub
	_floor(root, x0 - WALL_T * 0.5, x1 + WALL_T * 0.5, z_c - half_chord - 0.14, z_c + half_chord + 0.14, BASEMENT_Y, SPINE_FLOOR_COL, 2)
	if has_north_stub:
		_floor(root, x_mid - half_chord - 0.14, x_mid + half_chord + 0.14, z_c, z_north_end + 0.12, BASEMENT_Y, SPINE_FLOOR_COL, 2)

	# 3. Floor curbs (strictly broken open at T-junction mouths so walking 90 deg North/South never snags!)
	var curb_col := Color(0.32, 0.31, 0.30)
	var gap_half := half_chord + 0.02
	var w_seg_len := (x_mid - gap_half) - x0
	var e_seg_len := x1 - (x_mid + gap_half)
	# South curb along E-W bore
	if open_south_branch:
		_box(Vector3(w_seg_len, 0.12, 0.10), curb_col, Vector3(x0 + w_seg_len * 0.5, y_floor + 0.06, z_c - (half_chord - 0.03)), root, 1.0, true)
		_box(Vector3(e_seg_len, 0.12, 0.10), curb_col, Vector3(x1 - e_seg_len * 0.5, y_floor + 0.06, z_c - (half_chord - 0.03)), root, 1.0, true)
	else:
		_box(Vector3(x1 - x0, 0.12, 0.10), curb_col, Vector3(x_mid, y_floor + 0.06, z_c - (half_chord - 0.03)), root, 1.0, true)
	# North curb along E-W bore (always open at x_mid when has_north_stub)
	if has_north_stub:
		_box(Vector3(w_seg_len, 0.12, 0.10), curb_col, Vector3(x0 + w_seg_len * 0.5, y_floor + 0.06, z_c + (half_chord - 0.03)), root, 1.0, true)
		_box(Vector3(e_seg_len, 0.12, 0.10), curb_col, Vector3(x1 - e_seg_len * 0.5, y_floor + 0.06, z_c + (half_chord - 0.03)), root, 1.0, true)
		var ns_curb_len := z_north_end - (z_c + gap_half)
		if ns_curb_len > 0.1:
			var ns_cz := (z_c + gap_half) + ns_curb_len * 0.5
			for sx: float in [-1.0, 1.0]:
				_box(Vector3(0.10, 0.12, ns_curb_len), curb_col, Vector3(x_mid + sx * (half_chord - 0.03), y_floor + 0.06, ns_cz), root, 1.0, true)
	else:
		_box(Vector3(x1 - x0, 0.12, 0.10), curb_col, Vector3(x_mid, y_floor + 0.06, z_c + (half_chord - 0.03)), root, 1.0, true)

	# 4. Multi-line industrial utility chases matching Tunnel_H1_H2 & Tunnel_H2_H3 (kept strictly outside walkable mouths!)
	var bus_charcoal_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.23))
	var bus_warn_m := _pbr_mat("powdercoat", Color(0.84, 0.58, 0.14))
	var fiber_yel_m := _pbr_mat("powdercoat", Color(0.90, 0.76, 0.12))
	var gly_sup_m := _pbr_mat("powdercoat", Color(0.18, 0.46, 0.76))
	var gly_ret_m := _pbr_mat("powdercoat", Color(0.74, 0.34, 0.20))
	var pot_steel_m := _pbr_mat("brushed_steel", Color(0.74, 0.78, 0.82))
	var gw_slate_m := _pbr_mat("powdercoat", Color(0.28, 0.40, 0.52))
	var clamp_m := _pbr_mat("brushed_steel", Color(0.34, 0.37, 0.41))
	var brass_v_m := _pbr_mat("brushed_brass", Color(0.76, 0.58, 0.24))
	var valve_red_m := _pbr_mat("powdercoat", Color(0.78, 0.18, 0.16))

	var north_pipes: Array = [
		[0.64, 1.14, 0.032, gly_sup_m],
		[0.50, 1.10, 0.032, gly_ret_m],
		[0.36, 1.03, 0.022, pot_steel_m],
		[0.23, 0.95, 0.026, gw_slate_m],
	]

	# South haunch (z < z_c): Armored power busway + yellow fiber conduit
	if not open_south_branch:
		_prop_pbr_box(Vector3(x1 - x0, 0.085, 0.11), bus_charcoal_m, Vector3(x_mid, y_floor + 0.24, z_c - 0.96), root, false, true)
		_prop_cyl(0.022, 0.022, x1 - x0, fiber_yel_m, Vector3(x_mid, y_floor + 0.43, z_c - 1.06), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
		for bx: float in [x0 + 1.25, x0 + 2.50, x_mid, x1 - 2.50, x1 - 1.25]:
			_prop_pbr_box(Vector3(0.045, 0.34, 0.16), clamp_m, Vector3(bx, y_floor + 0.32, z_c - 1.03), root, false, false)
			_prop_pbr_box(Vector3(0.06, 0.092, 0.118), bus_warn_m, Vector3(bx, y_floor + 0.24, z_c - 0.96), root, false, false)
	else:
		# Broken cleanly at South cross-vault mouth for Tunnel_NS_45
		for seg: Array in [[x0, x_mid - 1.12], [x_mid + 1.12, x1]]:
			var sx0: float = float(seg[0])
			var sx1: float = float(seg[1])
			var slen := sx1 - sx0
			var scx := (sx0 + sx1) * 0.5
			_prop_pbr_box(Vector3(slen, 0.085, 0.11), bus_charcoal_m, Vector3(scx, y_floor + 0.24, z_c - 0.96), root, false, true)
			_prop_cyl(0.022, 0.022, slen, fiber_yel_m, Vector3(scx, y_floor + 0.43, z_c - 1.06), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)

	# North haunch (z > z_c): West & East pipe wings turning cleanly 90 deg North into the T-junction stub!
	for seg: Array in [[x0, x_mid - 1.12], [x_mid + 1.12, x1]]:
		var sx0: float = float(seg[0])
		var sx1: float = float(seg[1])
		var slen := sx1 - sx0
		var scx := (sx0 + sx1) * 0.5
		for np: Array in north_pipes:
			_prop_cyl(float(np[2]), float(np[2]), slen, np[3], Vector3(scx, y_floor + float(np[0]), z_c + float(np[1])), root, Vector3(0.0, 0.0, PI * 0.5), false, 14)
		_prop_pbr_box(Vector3(0.045, 0.54, 0.22), clamp_m, Vector3(scx, y_floor + 0.44, z_c + 1.08), root, false, false)

	# North stub haunch chases (x = x_mid +- 1.05, z = z_c + 1.12 .. z_north_end)
	if has_north_stub:
		var stub_p_z0 := z_c + 1.12
		var stub_p_len := z_north_end - stub_p_z0
		var stub_p_cz := (stub_p_z0 + z_north_end) * 0.5
		if stub_p_len > 0.15:
			# East wall of North stub: 4-pipe thermal & water chase
			for np: Array in north_pipes:
				_prop_cyl(float(np[2]), float(np[2]), stub_p_len, np[3], Vector3(x_mid + float(np[1]), y_floor + float(np[0]), stub_p_cz), root, Vector3(PI * 0.5, 0.0, 0.0), false, 12)
			# West wall of North stub: power busway + yellow fiber trunk
			_prop_pbr_box(Vector3(0.11, 0.085, stub_p_len), bus_charcoal_m, Vector3(x_mid - 0.96, y_floor + 0.24, stub_p_cz), root, false, false)
			_prop_cyl(0.022, 0.022, stub_p_len, fiber_yel_m, Vector3(x_mid - 1.06, y_floor + 0.43, stub_p_cz), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)

	# West-end bulkhead fire-stop glands & isolation handwheels beside H3 East hatch (when west_hab != "")
	if not west_hab.is_empty():
		var wheel_torus := TorusMesh.new()
		wheel_torus.inner_radius = 0.038
		wheel_torus.outer_radius = 0.056
		wheel_torus.rings = 14
		wheel_torus.ring_segments = 10
		_prop_pbr_box(Vector3(0.08, 0.38, 0.24), clamp_m, Vector3(x0 + 0.06, y_floor + 0.33, z_c - 1.02), root, false, false)
		_prop_pbr_box(Vector3(0.08, 0.58, 0.30), clamp_m, Vector3(x0 + 0.06, y_floor + 0.44, z_c + 1.06), root, false, false)
		for vi in range(north_pipes.size()):
			var np: Array = north_pipes[vi]
			var vy: float = y_floor + float(np[0])
			var vz: float = z_c + float(np[1])
			var vr: float = float(np[2])
			_prop_cyl(vr + 0.014, vr + 0.014, 0.08, brass_v_m, Vector3(x0 + 0.34, vy, vz), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
			_prop_cyl(0.011, 0.011, 0.08, brass_v_m, Vector3(x0 + 0.34, vy, vz - 0.045), root, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
			_prop_mesh(wheel_torus, valve_red_m if vi < 2 else gly_sup_m, Vector3(x0 + 0.34, vy, vz - 0.085), root, Vector3(PI * 0.5, 0.0, 0.0), false)

	# 5. Bolted Slate-Titanium Expansion Bulkheads
	if is_equal_approx(z_c, 0.0):
		# Block 1 H3 East stub: East bulkhead for future H7 (+60, 0) + removable North Block-2 tie-in bulkhead
		_build_expansion_bulkhead(
			root,
			Vector3(x1, y_floor, z_c),
			-PI * 0.5,
			"EXPANSION BULKHEAD · E-01",
			"EAST EXPANSION BULKHEAD — FUTURE H7 (+60, 0)",
			"EastExpansionBulkhead_H7",
			true
		)
		var b2_bk := _build_expansion_bulkhead(
			root,
			Vector3(x_mid, y_floor, z_north_end),
			PI,
			"BLOCK 2 TIE-IN · N-01",
			"NORTH T-JUNCTION — BLOCK 2 (H6) TIE-IN",
			"Block2TieInBulkhead",
			true
		)
		_mark_subtree_no_batch(b2_bk)
		_block2_tiein_bulkhead = b2_bk
	else:
		# Block 2 H6 mirror stub (z_c = +30.0): cap West ONLY when H6 hab isn't built yet; East H8 & North Row-3 always capped
		if west_hab.is_empty():
			var h6_bk := _build_expansion_bulkhead(
				root,
				Vector3(x0, y_floor, z_c),
				PI * 0.5,
				"BLOCK 2 HAB H6 · W-01",
				"H6 (+30, +30) EAST BASEMENT BULKHEAD",
				"WestBulkhead_H6",
				true
			)
			_mark_subtree_no_batch(h6_bk)
			_block2_h6_west_bulkhead = h6_bk
		_build_expansion_bulkhead(
			root,
			Vector3(x1, y_floor, z_c),
			-PI * 0.5,
			"EXPANSION BULKHEAD · E-02",
			"EAST EXPANSION BULKHEAD — FUTURE H8 (+60, +30)",
			"EastExpansionBulkhead_H8",
			true
		)
		_build_expansion_bulkhead(
			root,
			Vector3(x_mid, y_floor, z_north_end),
			PI,
			"ROW 3 TIE-IN · N-02",
			"NORTH EXPANSION BULKHEAD — FUTURE ROW 3 (Z=+60)",
			"NorthExpansionBulkhead_Row3",
			true
		)

	# 6. Non-Shadow Motion-Activated Crown LED Strips + Bounded Ambient Probe (0 new shadow omnis!)
	var crown_y := yc + r_in - 0.045
	var tunnel_warm := Color(1.0, 0.92, 0.80)
	var fx_w := _make_tunnel_nonshadow_fixture(root, Vector3(lerpf(x0, x1, 0.26), crown_y, z_c), Vector2(1.05, 0.24), tunnel_warm)
	var fx_e := _make_tunnel_nonshadow_fixture(root, Vector3(lerpf(x0, x1, 0.74), crown_y, z_c), Vector2(1.05, 0.24), tunnel_warm)
	var fx_n := _make_tunnel_nonshadow_fixture(root, Vector3(x_mid, crown_y, z_c + 1.55), Vector2(0.24, 1.05), tunnel_warm)
	var fx_all := [fx_w, fx_e, fx_n]
	var tun_dim_entries := _register_tunnel_motion_fixtures(fx_all)

	var amb_ew := _add_ambient_probe(
		root,
		"Amb_" + tunnel_name + "_EW",
		x0 - 0.10,
		x1 + 0.10,
		y_floor - 0.10,
		yc + r_in + 0.10,
		z_c - (r_in + 0.14),
		z_c + (r_in + 0.14),
		tunnel_warm
	)
	var amb_n := _add_ambient_probe(
		root,
		"Amb_" + tunnel_name + "_N",
		x_mid - (r_in + 0.14),
		x_mid + (r_in + 0.14),
		y_floor - 0.10,
		yc + r_in + 0.10,
		z_c + 0.10,
		z_north_end + 0.10,
		tunnel_warm
	)
	var z_stub := _register_ambient_zone(
		[amb_ew, amb_n],
		[
			[fx_w["light"], 1.0, (fx_w["light"] as Light3D).light_energy],
			[fx_e["light"], 1.0, (fx_e["light"] as Light3D).light_energy],
			[fx_n["light"], 1.0, (fx_n["light"] as Light3D).light_energy],
		],
		0.24,
		1.0,
		true,
		tunnel_name,
		"tunnel"
	)
	if not west_hab.is_empty():
		var z_west := get_ambient_zone(west_hab, "basement_spine")
		var d_west: Node = (_hab_doors.get(west_hab, {}) as Dictionary).get(west_door_key, null)
		if not z_west.is_empty() and d_west != null:
			_add_spill_link(z_stub, z_west, d_west, "slide", 0.50)
			if d_west.has_signal("openness_changed"):
				var cb := Callable(self, "_on_door_openness_changed")
				if not d_west.is_connected("openness_changed", cb):
					d_west.connect("openness_changed", cb)

	var motion: Node3D = TunnelMotionLightScript.new()
	motion.name = "TunnelMotionLight"
	motion.position = Vector3(0.0, 0.0, z_c + 0.65)
	root.add_child(motion)
	var trig_x0 := (x0 + TUNNEL_TRIGGER_INSET) if not west_hab.is_empty() else x0
	motion.call("setup", trig_x0, x1, y_floor, crown_y, 1.95, fx_all, null, 0.24)
	_tunnel_motions.append({"motion": motion, "fixtures": tun_dim_entries})
	motion.connect("state_changed", Callable(self, "_on_tunnel_motion_changed"))
	_apply_night_dimming()
	_batch_static_boxes(root)
	return root

func set_block2_tjunction_open(is_open: bool) -> void:
	## Unseals or re-seals the Block 2 tie-in pressure bulkhead at (x = +45.0, z = +2.60)
	## once Wave 2 Phase 4 completes the North-South underground brick leg Tunnel_NS_45.
	if _block2_tiein_bulkhead == null or not is_instance_valid(_block2_tiein_bulkhead):
		return
	_block2_tiein_bulkhead.visible = not is_open
	_set_subtree_collision_enabled(_block2_tiein_bulkhead, not is_open)

func _set_subtree_collision_enabled(node: Node, enabled: bool) -> void:
	if node == null or not is_instance_valid(node):
		return
	if node is CollisionShape3D:
		(node as CollisionShape3D).disabled = not enabled
	elif node is Area3D:
		var ar := node as Area3D
		if not ar.has_meta("_orig_monitoring"):
			ar.set_meta("_orig_monitoring", ar.monitoring)
		ar.monitoring = bool(ar.get_meta("_orig_monitoring", true)) if enabled else false
	elif node is CollisionObject3D:
		var co := node as CollisionObject3D
		if not co.has_meta("_orig_col_layer"):
			co.set_meta("_orig_col_layer", co.collision_layer)
		co.collision_layer = int(co.get_meta("_orig_col_layer", 1)) if enabled else 0
	for ch: Node in node.get_children():
		_set_subtree_collision_enabled(ch, enabled)

func build_block2_east_tjunction(parent: Node3D = null, unseal_south_bulkhead: bool = false) -> Node3D:
	## Reusable Block 2 Underground Brick Connector Builder (called by Wave2ConstructionController):
	##   1) Tunnel_NS_45: underground circular Martian-brick N-S bore at x = +45.0, z = +2.60 -> +30.0 m
	##      passing cleanly beneath the 18.8 m North Street (outer crown -0.16 m < -0.02 m Mars grade).
	##   2) Tunnel_H6_EastStub: Mirror cross-vault T-junction at (x = +45.0, z = +30.0), spanning
	##      x = +41.30 -> +48.70 m (capped East for future H8 (+60, +30) & North z = +32.60 for Row 3).
	## Zero new shadow-casting OmniLight3D nodes. Idempotent if already built.
	var target_parent := parent if parent != null else self
	if _block2_tjunction_root != null and is_instance_valid(_block2_tjunction_root):
		if unseal_south_bulkhead:
			set_block2_tjunction_open(true)
		return _block2_tjunction_root

	var b2_root := Node3D.new()
	b2_root.name = "Block2_EastTJunction"
	b2_root.add_to_group("review_basement")
	target_parent.add_child(b2_root)
	_block2_tjunction_root = b2_root

	var ox := H2_X1 + WALL_T # 11.30 m
	var x0 := HAB_SPACING_X + ox # +41.30 m
	var x1 := HAB_SPACING_X * 2.0 - ox # +48.70 m
	var x_mid := (x0 + x1) * 0.5 # +45.00 m
	var z_ns_start := 2.60
	var z_b2 := 30.0

	# --- 1. Tunnel_NS_45 (x = +45.0 m, z = +2.60 -> +30.0 m underground beneath North Street) ---
	var ns_root := Node3D.new()
	ns_root.name = "Tunnel_NS_45"
	ns_root.add_to_group("review_basement")
	b2_root.add_child(ns_root)

	var yc := TUNNEL_Y_C
	var r_in := TUNNEL_R_IN
	var r_out := TUNNEL_R_OUT
	var y_floor := BASEMENT_Y + FLOOR_T * 0.5
	var dy_floor := y_floor - yc
	var half_chord := sqrt(maxf(0.01, r_in * r_in - dy_floor * dy_floor))
	var a_start := atan2(dy_floor, half_chord)
	var a_end := PI - a_start

	var st_ns := SurfaceTool.new()
	st_ns.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_mitered_barrel_ns(st_ns, x_mid, z_ns_start - 0.02, z_b2, false, true, yc, r_in, r_out, a_start, a_end, 28, 32)
	var mi_ns := MeshInstance3D.new()
	mi_ns.name = "TunnelNSBrickBarrel"
	mi_ns.mesh = st_ns.commit()
	mi_ns.material_override = _ensure_tunnel_brick_mat()
	mi_ns.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	ns_root.add_child(mi_ns)
	mi_ns.create_trimesh_collision()

	# Flat concrete floor & side curbs along Tunnel_NS_45
	_floor(ns_root, x_mid - half_chord - 0.14, x_mid + half_chord + 0.14, z_ns_start - 0.06, z_b2, BASEMENT_Y, SPINE_FLOOR_COL, 2)
	var ns_curb_z1 := z_b2 - (half_chord + 0.02)
	var ns_curb_len := ns_curb_z1 - z_ns_start
	var ns_curb_cz := (z_ns_start + ns_curb_z1) * 0.5
	var curb_col := Color(0.32, 0.31, 0.30)
	for sx: float in [-1.0, 1.0]:
		_box(Vector3(0.10, 0.12, ns_curb_len), curb_col, Vector3(x_mid + sx * (half_chord - 0.03), y_floor + 0.06, ns_curb_cz), ns_root, 1.0, true)

	# Full multi-line utility chases along West (Power/Fiber) & East (Glycol/Water) haunches of Tunnel_NS_45
	var bus_charcoal_m := _pbr_mat("powdercoat", Color(0.18, 0.20, 0.23))
	var bus_warn_m := _pbr_mat("powdercoat", Color(0.84, 0.58, 0.14))
	var fiber_yel_m := _pbr_mat("powdercoat", Color(0.90, 0.76, 0.12))
	var gly_sup_m := _pbr_mat("powdercoat", Color(0.18, 0.46, 0.76))
	var gly_ret_m := _pbr_mat("powdercoat", Color(0.74, 0.34, 0.20))
	var pot_steel_m := _pbr_mat("brushed_steel", Color(0.74, 0.78, 0.82))
	var gw_slate_m := _pbr_mat("powdercoat", Color(0.28, 0.40, 0.52))
	var clamp_m := _pbr_mat("brushed_steel", Color(0.34, 0.37, 0.41))
	var pipe_z1 := z_b2 - 1.12
	var pipe_len := pipe_z1 - z_ns_start
	var pipe_cz := (z_ns_start + pipe_z1) * 0.5
	_prop_pbr_box(Vector3(0.11, 0.085, pipe_len), bus_charcoal_m, Vector3(x_mid - 0.96, y_floor + 0.24, pipe_cz), ns_root, false, false)
	_prop_cyl(0.022, 0.022, pipe_len, fiber_yel_m, Vector3(x_mid - 1.06, y_floor + 0.43, pipe_cz), ns_root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	for np: Array in [[0.64, 1.14, 0.032, gly_sup_m], [0.50, 1.10, 0.032, gly_ret_m], [0.36, 1.03, 0.022, pot_steel_m], [0.23, 0.95, 0.026, gw_slate_m]]:
		_prop_cyl(float(np[2]), float(np[2]), pipe_len, np[3], Vector3(x_mid + float(np[1]), y_floor + float(np[0]), pipe_cz), ns_root, Vector3(PI * 0.5, 0.0, 0.0), false, 12)
	for bi in range(1, 14):
		var bz := lerpf(z_ns_start, pipe_z1, float(bi) / 14.0)
		_prop_pbr_box(Vector3(0.16, 0.34, 0.045), clamp_m, Vector3(x_mid - 1.03, y_floor + 0.32, bz), ns_root, false, false)
		_prop_pbr_box(Vector3(0.118, 0.092, 0.06), bus_warn_m, Vector3(x_mid - 0.96, y_floor + 0.24, bz), ns_root, false, false)
		_prop_pbr_box(Vector3(0.22, 0.54, 0.045), clamp_m, Vector3(x_mid + 1.08, y_floor + 0.44, bz), ns_root, false, false)

	# Non-shadow motion-lit ceiling strips + bounded ambient probe along Tunnel_NS_45
	var crown_y := yc + r_in - 0.045
	var tunnel_warm := Color(1.0, 0.92, 0.80)
	var ns_fxs: Array = []
	for lz: float in [6.8, 12.8, 18.8, 24.8]:
		ns_fxs.append(_make_tunnel_nonshadow_fixture(ns_root, Vector3(x_mid, crown_y, lz), Vector2(0.24, 1.05), tunnel_warm))
	var ns_dim_entries := _register_tunnel_motion_fixtures(ns_fxs)
	var amb_ns := _add_ambient_probe(
		ns_root,
		"Amb_Tunnel_NS_45",
		x_mid - (r_in + 0.14),
		x_mid + (r_in + 0.14),
		y_floor - 0.10,
		yc + r_in + 0.10,
		z_ns_start - 0.10,
		z_b2 + 0.10,
		tunnel_warm
	)
	var ns_w_lights: Array = []
	for fx in ns_fxs:
		var l: Light3D = fx["light"] as Light3D
		ns_w_lights.append([l, 1.0, l.light_energy])
	_register_ambient_zone([amb_ns], ns_w_lights, 0.24, 1.0, true, "Tunnel_NS_45", "tunnel")

	var ns_motion: Node3D = TunnelMotionLightScript.new()
	ns_motion.name = "TunnelMotionLight"
	ns_motion.position = Vector3(0.0, 0.0, (z_ns_start + z_b2) * 0.5)
	ns_root.add_child(ns_motion)
	ns_motion.call("setup", x_mid - 1.35, x_mid + 1.35, y_floor, crown_y, (z_b2 - z_ns_start) * 0.5, ns_fxs, null, 0.24)
	_tunnel_motions.append({"motion": ns_motion, "fixtures": ns_dim_entries})
	ns_motion.connect("state_changed", Callable(self, "_on_tunnel_motion_changed"))
	_batch_static_boxes(ns_root)

	# --- 2. Tunnel_H6_EastStub (Mirror Cross-Vault T-Junction at x = +45.0, z = +30.0) ---
	# When H6 exists, H6 is rotated PI so its World East doorway is local "tunnel_w" (open passage, no west bulkhead!).
	var h6_west_hab := "H6" if _hab_doors.has("H6") else ""
	_build_east_tjunction_stub(x0, x1, z_b2, "Tunnel_H6_EastStub", h6_west_hab, true, true, b2_root, "tunnel_w")
	if unseal_south_bulkhead:
		set_block2_tjunction_open(true)
	_apply_night_dimming()
	return b2_root

func ensure_block2_habs_and_tunnels() -> Dictionary:
	## Lazily and idempotently builds all 3 true walkable carbon-copy empty Block 2 habs
	## (H4 at x=-30, H5 at x=0, H6 at x=+30; all at z=+30.0 with rotation.y=PI so airlocks face SOUTH)
	## plus Block 2 E-W circular brick tunnels (Tunnel_H4_H5, Tunnel_H5_H6) and Block2_EastTJunction.
	## All stages start hidden & collision-disabled until revealed via apply_block2_hab_state() / set_block2_tunnels_open().
	if _block2_built:
		return {
			"habs": _block2_habs,
			"ew_tunnels": _block2_ew_tunnels,
			"tjunction": _block2_tjunction_root,
		}
	_block2_built = true
	_block2_habs.clear()
	_block2_ew_tunnels.clear()

	# Under rotation.y = PI, local -X (has_west_tunnel) points WORLD EAST (+X) and local +X (has_east_tunnel) points WORLD WEST (-X):
	#   H4 (-30, +30): World East -> Tunnel_H4_H5  => has_west_tunnel = true,  has_east_tunnel = false
	#   H5 (  0, +30): World East -> Tunnel_H5_H6, World West -> Tunnel_H4_H5 => both true
	#   H6 (+30, +30): World East -> Tunnel_H6_EastStub, World West -> Tunnel_H5_H6 => both true
	var b2_configs: Array = [
		["H4", BLOCK2_HAB_XS[0], true, false],
		["H5", BLOCK2_HAB_XS[1], true, true],
		["H6", BLOCK2_HAB_XS[2], true, true],
	]
	for cfg: Array in b2_configs:
		var rec := _build_hab_instance(
			str(cfg[0]),
			float(cfg[1]),
			bool(cfg[2]),
			bool(cfg[3]),
			BLOCK2_HAB_Z,
			PI,
			true
		)
		_block2_habs.append(rec)

	# Block 2 E-W circular Martian-brick tunnels at z = +30.0 m (rotated habs map World East = "tunnel_w", World West = "tunnel_e")
	var ox := H2_X1 + WALL_T # 11.30 m
	var t_h4_h5 := _build_tunnel(
		-HAB_SPACING_X + ox, -ox, "Tunnel_H4_H5", "← H4  ·  TUNNEL  ·  H5 →",
		"H4", "H5", BLOCK2_HAB_Z, "tunnel_w", "tunnel_e", self
	)
	var t_h5_h6 := _build_tunnel(
		ox, HAB_SPACING_X - ox, "Tunnel_H5_H6", "← H5  ·  TUNNEL  ·  H6 →",
		"H5", "H6", BLOCK2_HAB_Z, "tunnel_w", "tunnel_e", self
	)
	_block2_ew_tunnels.append(t_h4_h5)
	_block2_ew_tunnels.append(t_h5_h6)

	# Build Block2_EastTJunction (if already built earlier with a WestBulkhead_H6 cap, unseal that cap now that H6 exists!)
	build_block2_east_tjunction(self, false)
	if _block2_h6_west_bulkhead != null and is_instance_valid(_block2_h6_west_bulkhead):
		_block2_h6_west_bulkhead.visible = false
		_set_subtree_collision_enabled(_block2_h6_west_bulkhead, false)

	# Start all 3 Block 2 habs & Block 2 tunnels hidden + collision-disabled until revealed by construction stages
	for hi in range(_block2_habs.size()):
		apply_block2_hab_state(hi, false, false, false, false, 0)
	set_block2_tunnels_open(false, false)

	call_deferred("_bake_static_shell")
	return {
		"habs": _block2_habs,
		"ew_tunnels": _block2_ew_tunnels,
		"tjunction": _block2_tjunction_root,
	}

func apply_block2_hab_state(
	hab_index: int,
	show_basement: bool,
	show_living: bool,
	show_roof: bool,
	lights_powered: bool,
	installed_furniture_count: int,
	roof_panels_installed: int = -1
) -> void:
	## Reveal/hide individual construction stages of empty Block 2 hab (0=H4, 1=H5, 2=H6) with strict
	## recursive collision toggling so hidden parts never block walking or construction vehicles.
	## roof_panels_installed < 0 keeps backward-compatible behavior (12 if show_roof else 0);
	## 0..12 reveals RoofPanel_00..RoofPanel_(count-1) cleanly from World West to World East.
	if hab_index < 0 or hab_index >= BLOCK2_HAB_NAMES.size():
		return
	var panel_count := clampi(roof_panels_installed, 0, BLOCK2_ROOF_PANEL_COUNT) if roof_panels_installed >= 0 else (BLOCK2_ROOF_PANEL_COUNT if show_roof else 0)
	var eff_show_roof := panel_count > 0
	var any_shown := show_basement or show_living or eff_show_roof or lights_powered or installed_furniture_count > 0
	if not _block2_built:
		if not any_shown:
			return
		ensure_block2_habs_and_tunnels()
	if hab_index >= _block2_habs.size():
		return
	var rec: Dictionary = _block2_habs[hab_index]
	var hab_root: Node3D = rec["hab_root"] as Node3D
	var bsmt_shell: Node3D = rec["basement_shell"] as Node3D
	var liv_shell: Node3D = rec["living_shell"] as Node3D
	var roof_shell: Node3D = rec["roof_shell"] as Node3D
	var roof_panels: Array = rec.get("roof_panels", []) as Array
	var furn_nodes: Array = rec["furniture_nodes"] as Array
	var hname: String = str(rec["name"])
	var clamped_furn := clampi(installed_furniture_count, 0, furn_nodes.size())

	var root_vis := show_basement or show_living or eff_show_roof or clamped_furn > 0
	if hab_root != null and is_instance_valid(hab_root):
		hab_root.visible = root_vis
	if bsmt_shell != null and is_instance_valid(bsmt_shell):
		bsmt_shell.visible = show_basement
		_set_subtree_collision_enabled(bsmt_shell, root_vis and show_basement)
	if liv_shell != null and is_instance_valid(liv_shell):
		liv_shell.visible = show_living
		_set_subtree_collision_enabled(liv_shell, root_vis and show_living)
	if roof_shell != null and is_instance_valid(roof_shell):
		roof_shell.visible = eff_show_roof
		if roof_panels.is_empty():
			_set_subtree_collision_enabled(roof_shell, root_vis and eff_show_roof)
		else:
			for pi in range(roof_panels.size()):
				var rp_node: Node3D = roof_panels[pi] as Node3D
				if rp_node != null and is_instance_valid(rp_node):
					var pvis := root_vis and (pi < panel_count)
					rp_node.visible = pvis
					_set_subtree_collision_enabled(rp_node, pvis)

	for fi in range(furn_nodes.size()):
		var fn: Node3D = furn_nodes[fi] as Node3D
		if fn != null and is_instance_valid(fn):
			var fvis := root_vis and (fi < clamped_furn)
			fn.visible = fvis
			_set_subtree_collision_enabled(fn, fvis)

	var powered := root_vis and lights_powered
	_unpowered_habs[hname] = not powered
	var eff_panels := panel_count if root_vis else 0
	_block2_roof_panel_counts[hname] = eff_panels
	rec["show_basement"] = show_basement
	rec["show_living"] = show_living
	rec["show_roof"] = eff_show_roof
	rec["roof_panels_installed"] = eff_panels
	rec["lights_powered"] = powered
	rec["installed_furniture_count"] = clamped_furn

	_cull_dirty = true
	_apply_night_dimming()
	_update_hab_light_culling(true)

func set_block2_tunnels_open(ew_tunnels_visible: bool, ns_tiein_open: bool) -> void:
	## Toggle Block 2 E-W circular brick tunnels (Tunnel_H4_H5, Tunnel_H5_H6) and Block2_EastTJunction
	## visibility/collision + unseal/seal the Block 1 H3 East tie-in bulkhead cleanly.
	if not _block2_built:
		if not ew_tunnels_visible and not ns_tiein_open:
			return
		ensure_block2_habs_and_tunnels()
	_block2_ew_tunnels_visible = ew_tunnels_visible
	_block2_ns_tiein_open = ns_tiein_open
	for tnode: Node3D in _block2_ew_tunnels:
		if tnode != null and is_instance_valid(tnode):
			tnode.visible = ew_tunnels_visible
			_set_subtree_collision_enabled(tnode, ew_tunnels_visible)
	if _block2_tjunction_root != null and is_instance_valid(_block2_tjunction_root):
		var show_tj := ew_tunnels_visible or ns_tiein_open
		_block2_tjunction_root.visible = show_tj
		_set_subtree_collision_enabled(_block2_tjunction_root, show_tj)
		if _block2_h6_west_bulkhead != null and is_instance_valid(_block2_h6_west_bulkhead):
			_block2_h6_west_bulkhead.visible = false
			_set_subtree_collision_enabled(_block2_h6_west_bulkhead, false)
	set_block2_tjunction_open(ns_tiein_open)
	_cull_dirty = true
	_update_hab_light_culling(true)

func get_block2_hab_info(hab_index: int) -> Dictionary:
	## Pure-math world-space anchor coordinates for Block 2 hab (0=H4, 1=H5, 2=H6) oriented with
	## South-facing airlocks (origin = (hx, 0, +30.0), rotation.y = PI). Safe to call before spawning!
	var idx := clampi(hab_index, 0, BLOCK2_HAB_NAMES.size() - 1)
	var hx: float = float(BLOCK2_HAB_XS[idx])
	var hz: float = BLOCK2_HAB_Z
	var f_up := LIVING_Y + FLOOR_T * 0.5 # +0.19 m
	var f_dn := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m
	# Local -> world under origin=(hx, 0, hz) & rot_y=PI: (lx, ly, lz) -> (hx - lx, ly, hz - lz)
	var to_w := func(lx: float, ly: float, lz: float) -> Vector3:
		return Vector3(hx - lx, ly, hz - lz)
	return {
		"index": idx,
		"name": BLOCK2_HAB_NAMES[idx],
		"origin": Vector3(hx, 0.0, hz),
		"rotation_y": PI,
		"airlock_ramp_toe": to_w.call(0.0, 0.02, 11.40), # world z = +18.60 (South-facing onto North Street)
		"airlock_outer": to_w.call(0.0, f_up, 8.40), # world z = +21.60
		"airlock_entry": to_w.call(0.0, f_up, 5.10), # world z = +24.90
		"common_center": to_w.call(0.0, f_up, 3.00), # world z = +27.00
		"stair_top": to_w.call(-1.60, f_up, STAIR_Z),
		"stair_foot": to_w.call(2.50, f_dn, STAIR_Z),
		"basement_spine": to_w.call(0.0, f_dn, 0.0),
		"furniture_order": BLOCK2_FURNITURE_ORDER.duplicate(),
		"furniture_rooms": {
			"berth1": to_w.call(-7.80, f_up, -3.79),
			"berth2": to_w.call(-7.80, f_up, -1.09),
			"berth3": to_w.call(7.80, f_up, -3.79),
			"berth4": to_w.call(7.80, f_up, -1.09),
			"hygiene": to_w.call(0.0, f_up, -2.25),
			"galley_dining": to_w.call(6.50, f_up, 3.30),
			"lounge": to_w.call(-7.20, f_up, 3.40),
			"basement_benches": to_w.call(4.50, f_dn, -2.95),
		},
	}

func _batch_static_boxes(container: Node3D) -> void:
	## Merge static PrimitiveMesh & single-surface ArrayMesh props under container by
	## (material, cast_shadow, gi_mode) into batched ArrayMeshes while preserving UVs, normals & colliders.
	if container == null:
		return
	var groups: Dictionary = {}
	_collect_batchable_boxes(container, Transform3D.IDENTITY, groups)
	for key: String in groups.keys():
		var entries: Array = groups[key]
		if entries.size() < 2:
			continue
		var first_mi: MeshInstance3D = entries[0]["mi"]
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for entry: Dictionary in entries:
			var mi: MeshInstance3D = entry["mi"]
			var xf: Transform3D = entry["xf"]
			var arrays: Array
			if mi.mesh is PrimitiveMesh:
				arrays = (mi.mesh as PrimitiveMesh).get_mesh_arrays()
			elif mi.mesh is ArrayMesh:
				arrays = (mi.mesh as ArrayMesh).surface_get_arrays(0)
			else:
				continue
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV] != null else PackedVector2Array()
			var idxs: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			var normal_basis := xf.basis.inverse().transposed()
			var has_uv := uvs.size() == verts.size()
			if idxs.size() > 0:
				for idx: int in idxs:
					if has_uv:
						st.set_uv(uvs[idx])
					st.set_normal((normal_basis * norms[idx]).normalized())
					st.add_vertex(xf * verts[idx])
			else:
				for vi in range(verts.size()):
					if has_uv:
						st.set_uv(uvs[vi])
					st.set_normal((normal_basis * norms[vi]).normalized())
					st.add_vertex(xf * verts[vi])
			mi.mesh = null
		var merged := MeshInstance3D.new()
		merged.name = "BatchedProps_" + key
		merged.mesh = st.commit()
		merged.material_override = first_mi.material_override
		merged.cast_shadow = first_mi.cast_shadow
		merged.gi_mode = first_mi.gi_mode
		container.add_child(merged)

func _collect_batchable_boxes(node: Node, parent_xf: Transform3D, groups: Dictionary) -> void:
	for child: Node in node.get_children():
		if not (child is Node3D):
			continue
		if child.get_script() != null or child.name.begins_with("Batched"):
			continue # skip animated/interactive subtrees and already room-batched meshes
		var c3d := child as Node3D
		var cur_xf := parent_xf * c3d.transform
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			if mi.has_meta("no_batch"):
				continue
			var batchable_mesh := (mi.mesh is PrimitiveMesh) or (mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).get_surface_count() == 1)
			if mi.visible and batchable_mesh and mi.material_override is StandardMaterial3D:
				var sm := mi.material_override as StandardMaterial3D
				if not sm.emission_enabled:
					var key := "%d_%d_%d" % [sm.get_instance_id(), mi.cast_shadow, mi.gi_mode]
					if not groups.has(key):
						groups[key] = []
					(groups[key] as Array).append({"mi": mi, "xf": cur_xf})
		_collect_batchable_boxes(child, cur_xf, groups)

func _build_interior_lights(
	hab_root: Node3D,
	up_parent: Node3D = null,
	down_parent: Node3D = null,
	empty_block2: bool = false
) -> void:
	## 1:1 fixture-matched warm ~5500K lighting across every room and common zone,
	## wired 1:1 to interactive physical wall switch panels (1 panel per small room,
	## 1 switch per upstairs hallway, East + West panels for Common, plus Basement Spine & Storage).
	var up_root := Node3D.new()
	up_root.name = "InteriorLightsUpstairs"
	up_root.add_to_group("review_living")
	(up_parent if up_parent != null else hab_root).add_child(up_root)

	var down_root := Node3D.new()
	down_root.name = "InteriorLightsBasement"
	down_root.add_to_group("review_basement")
	(down_parent if down_parent != null else hab_root).add_child(down_root)

	var warm_5500k := Color(1.0, 0.955, 0.89) # warm-alive ~5500K sunlit white
	var berth_warm := Color(1.0, 0.92, 0.82) # cozy warm residential white
	var clean_5500k := Color(1.0, 0.97, 0.93) # crisp 5500K hygiene / medical white
	var par_warm := Color(1.0, 0.94, 0.92) # bright 5500K agronomy work light + subtle warmth
	var storm_warm := Color(1.0, 0.90, 0.76) # calm sheltered warm white

	# --- UPSTAIRS COMMON (6 suspended linear pendants; single N-S center fixture) ---
	var fx_teleops := _pendant_fixture(up_root, Vector3(-8.3, 2.74, 1.85), 1.45, 1.45, 9.5, warm_5500k)
	var fx_lounge := _pendant_fixture(up_root, Vector3(-8.15, 2.74, 4.35), 1.55, 1.55, 9.5, warm_5500k)
	var fx_w_common := _pendant_fixture(up_root, Vector3(-3.2, 2.92, 2.75), 1.45, 1.45, 9.5, warm_5500k)
	var fx_center := _pendant_fixture(up_root, Vector3(0.0, 3.04, 3.00), 2.20, 1.85, 10.5, warm_5500k, true)
	var fx_dining := _pendant_fixture(up_root, Vector3(4.8, 2.88, 3.30), 1.55, 1.55, 9.5, warm_5500k)
	var fx_kitchen := _pendant_fixture(up_root, Vector3(8.6, 2.74, 2.80), 1.55, 1.60, 9.5, warm_5500k)

	# Common West Panel (3 switches) & Common East Panel (3 switches) beside hallway mouths
	var sws_common: Array[Node] = []
	sws_common.append_array(_add_switch_panel(up_root, Vector3(-5.25, 1.42, 0.455), 0.0, "COMMON WEST", [
		{"label": "TELEOPS", "fx": fx_teleops},
		{"label": "LOUNGE", "fx": fx_lounge},
		{"label": "W COMMON", "fx": fx_w_common},
	]))
	sws_common.append_array(_add_switch_panel(up_root, Vector3(5.25, 1.42, 0.455), 0.0, "COMMON EAST", [
		{"label": "CENTER", "fx": fx_center},
		{"label": "DINING", "fx": fx_dining},
		{"label": "KITCHEN", "fx": fx_kitchen},
	]))

	# --- UPSTAIRS HALLWAYS (1 N-S linear pendant & 1 switch per hallway) ---
	var fx_whall := _pendant_fixture(up_root, Vector3(-3.38, 2.72, -2.25), 1.65, 1.15, 6.8, warm_5500k, true)
	var fx_ehall := _pendant_fixture(up_root, Vector3(3.38, 2.72, -2.25), 1.65, 1.15, 6.8, warm_5500k, true)
	var sws_whall := _add_switch_panel(up_root, Vector3(-2.305, 1.42, -0.25), -PI * 0.5, "W HALL", [{"label": "W HALL", "fx": fx_whall}])
	var sws_ehall := _add_switch_panel(up_root, Vector3(2.305, 1.42, -0.25), PI * 0.5, "E HALL", [{"label": "E HALL", "fx": fx_ehall}])

	# --- UPSTAIRS SMALL ROOMS (1 panel per berth & hygiene pod right inside door; all start OFF by default) ---
	# Per-crew Kelvin warmth + softened shadows + strictly-contained non-shadow bounce fills (0 wall bleed, 0 extra shadow omnis!)
	var is_player_hab := (hab_root.name == "H2_PLAYER") and not empty_block2
	var b1_col := berth_warm if empty_block2 else _berth_kelvin_color(hab_root.name, 1)
	var b2_col := berth_warm if empty_block2 else _berth_kelvin_color(hab_root.name, 2)
	var b3_col := berth_warm if empty_block2 else _berth_kelvin_color(hab_root.name, 3)
	var b4_col := berth_warm if empty_block2 else _berth_kelvin_color(hab_root.name, 4)
	var fx_b1 := _pendant_fixture(up_root, Vector3(-7.8, 2.66, -3.8625), 1.15, 1.45, 7.4, b1_col)
	var fx_b2 := _pendant_fixture(up_root, Vector3(-7.8, 2.68, -1.0875), 1.15, 1.45, 7.4, b2_col)
	var fx_b3 := _pendant_fixture(up_root, Vector3(7.8, 2.66, -3.8625), 1.15, 1.45, 7.4, b3_col)
	var fx_b4 := _pendant_fixture(up_root, Vector3(7.8, 2.68, -1.0875), 1.15, 1.45, 7.4, b4_col)
	_add_berth_soft_ambient_fill(fx_b1["light"], Vector3(-7.8, 1.50, -3.7875), b1_col)
	_add_berth_soft_ambient_fill(fx_b2["light"], Vector3(-7.8, 1.50, -1.0875), b2_col)
	_add_berth_soft_ambient_fill(fx_b3["light"], Vector3(7.8, 1.50, -3.7875), b3_col)
	_add_berth_soft_ambient_fill(fx_b4["light"], Vector3(7.8, 1.50, -1.0875), b4_col)
	var sws_b1 := _add_switch_panel(up_root, Vector3(-4.755, 1.42, -4.175), -PI * 0.5, "BERTH 1", [{"label": "BERTH 1", "fx": fx_b1}], false)
	var sws_b2 := _add_switch_panel(up_root, Vector3(-4.755, 1.42, -1.40), -PI * 0.5, "BERTH 2", [{"label": "BERTH 2", "fx": fx_b2}], false)
	var sws_b3 := _add_switch_panel(up_root, Vector3(4.755, 1.42, -4.175), PI * 0.5, "BERTH 3", [{"label": "BERTH 3", "fx": fx_b3}], false)
	var sws_b4 := _add_switch_panel(up_root, Vector3(4.755, 1.42, -1.40), PI * 0.5, "BERTH 4", [{"label": "BERTH 4", "fx": fx_b4}], false)

	var stall_soft := Color(1.0, 0.95, 0.88)
	var vanity_4000k := Color(1.0, 0.96, 0.91) # soft flattering 4000K mirror vanity light (no harsh top-down face shadows)
	var vanity_y := LIVING_Y + FLOOR_T * 0.5 + 2.01 # 10 cm cleanly above mirror top edge (mirror top = floor_top + 1.91)
	var hyg_mid_x := 1.075 # exact midpoint between wet wall (±0.15) and corridor wall (±2.00)
	var hyg_south_z := H2_Z0 # inner face of SHELL_S inside shower stalls (-5.10)
	var hyg_north_z := 0.30 - WALL_T * 0.5 # inner face of hygiene north wall inside toilet cubicles (+0.15)

	var fx_hyg_w := _vanity_mirror_fixture(up_root, Vector3(-WALL_T * 0.5, vanity_y, -2.25), -1.0, 0.84, 1.20, 6.0, vanity_4000k)
	_add_hygiene_soft_ambient_fill(fx_hyg_w["light"], Vector3(-hyg_mid_x, 1.65, -2.25), vanity_4000k)
	var fx_shw_w := _wall_sconce_fixture(up_root, Vector3(-hyg_mid_x, vanity_y, hyg_south_z), Vector3(0.0, 0.0, 1.0), 0.48, 0.65, 4.2, stall_soft)
	var fx_toi_w := _wall_sconce_fixture(up_root, Vector3(-hyg_mid_x, vanity_y, hyg_north_z), Vector3(0.0, 0.0, -1.0), 0.48, 0.65, 4.2, stall_soft)
	var sws_hyg_w := _add_switch_panel(up_root, Vector3(-1.995, 1.42, -1.52), PI * 0.5, "HYGIENE W", [
		{"label": "VANITY", "fx": fx_hyg_w},
		{"label": "SHOWER", "fx": fx_shw_w},
		{"label": "TOILET", "fx": fx_toi_w},
	], false)

	var fx_hyg_e := _vanity_mirror_fixture(up_root, Vector3(WALL_T * 0.5, vanity_y, -2.25), 1.0, 0.84, 1.20, 6.0, vanity_4000k)
	_add_hygiene_soft_ambient_fill(fx_hyg_e["light"], Vector3(hyg_mid_x, 1.65, -2.25), vanity_4000k)
	var fx_shw_e := _wall_sconce_fixture(up_root, Vector3(hyg_mid_x, vanity_y, hyg_south_z), Vector3(0.0, 0.0, 1.0), 0.48, 0.65, 4.2, stall_soft)
	var fx_toi_e := _wall_sconce_fixture(up_root, Vector3(hyg_mid_x, vanity_y, hyg_north_z), Vector3(0.0, 0.0, -1.0), 0.48, 0.65, 4.2, stall_soft)
	var sws_hyg_e := _add_switch_panel(up_root, Vector3(1.995, 1.42, -1.52), -PI * 0.5, "HYGIENE E", [
		{"label": "VANITY", "fx": fx_hyg_e},
		{"label": "SHOWER", "fx": fx_shw_e},
		{"label": "TOILET", "fx": fx_toi_e},
	], false)

	# --- BASEMENT FLUSH CEILING PANELS (flush under BASEMENT_CEIL_Y = -0.15 m) ---
	var b_fix_y := BASEMENT_CEIL_Y - 0.02
	var fx_sp1 := _ceiling_panel_fixture(down_root, Vector3(-8.2, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	var fx_sp2 := _ceiling_panel_fixture(down_root, Vector3(-2.7, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	var fx_sp3 := _ceiling_panel_fixture(down_root, Vector3(2.7, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	var fx_sp4 := _ceiling_panel_fixture(down_root, Vector3(8.2, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	# Panel faces South (yaw = PI), so local +X maps to world -X (West); order E2..W1 puts W1..E2 monotonically West->East
	var sws_spine := _add_switch_panel(down_root, Vector3(-2.90, -1.33, 0.645), PI, "SPINE LIGHTS", [
		{"label": "SPINE E2", "fx": fx_sp4},
		{"label": "SPINE E1", "fx": fx_sp3},
		{"label": "SPINE W2", "fx": fx_sp2},
		{"label": "SPINE W1", "fx": fx_sp1},
	])

	var is_h1 := (hab_root.name == "H1")
	var is_h3 := (hab_root.name == "H3")
	var fx_lab_a := _ceiling_panel_fixture(down_root, Vector3(-8.36, b_fix_y, -2.95), Vector2(1.40, 0.44), 1.40, 7.2, warm_5500k)
	var fx_lab_b := _ceiling_panel_fixture(down_root, Vector3(-2.79, b_fix_y, -2.95), Vector2(1.40, 0.44), 1.40, 7.2, warm_5500k)
	var fx_lab_c := _ceiling_panel_fixture(
		down_root,
		Vector3(2.79, b_fix_y, -2.95),
		Vector2(1.50, 0.46) if is_player_hab else Vector2(1.40, 0.44),
		1.55 if is_player_hab else 1.45,
		7.8 if is_player_hab else 7.4,
		par_warm if is_player_hab else warm_5500k
	)
	var fx_lab_p := _ceiling_panel_fixture(down_root, Vector3(8.36, b_fix_y, -2.95), Vector2(1.50, 0.46), 1.55, 7.8 if is_player_hab else 7.5, par_warm if is_player_hab else warm_5500k)
	# All lab lights start OFF by default except H2_PLAYER's unified B-03+B-04 Player Agronomy Executive Suite!
	var sw_la := "LAB B-01" if empty_block2 else ("NOC / TELEOPS" if is_h1 else ("GEOPHYSICS" if is_h3 else "SYNBIO LAB"))
	var sw_lb := "LAB B-02" if empty_block2 else ("UTILITIES" if is_h1 else ("SUITS & ROBOTICS" if is_h3 else "GEOCHEM LAB"))
	var sw_lc := "SUITE WEST" if empty_block2 else ("SHOP WEST" if is_h1 else ("CERAMICS WEST" if is_h3 else "PLAYER LAB W"))
	var sw_lp := "SUITE EAST" if empty_block2 else ("SHOP EAST" if is_h1 else ("CERAMICS EAST" if is_h3 else "PLAYER LAB"))
	var sws_lab_a := _add_switch_panel(down_root, Vector3(-7.50, -1.33, -0.955), PI, sw_la, [{"label": sw_la, "fx": fx_lab_a}], false)
	var sws_lab_b := _add_switch_panel(down_root, Vector3(-1.95, -1.33, -0.955), PI, sw_lb, [{"label": sw_lb, "fx": fx_lab_b}], false)
	var sws_lab_c := _add_switch_panel(down_root, Vector3(3.63, -1.33, -0.955), PI, sw_lc, [{"label": sw_lc, "fx": fx_lab_c}], is_player_hab)
	var sws_lab_p := _add_switch_panel(down_root, Vector3(9.20, -1.33, -0.955), PI, sw_lp, [{"label": sw_lp, "fx": fx_lab_p}], is_player_hab)
	# Dual linked doorway switches for the unified double-width B-03+B-04 Executive Suite across all 3 habs:
	# toggling EITHER spine doorway switch flips both halves of the unified bay together cleanly.
	if not sws_lab_c.is_empty() and not sws_lab_p.is_empty():
		var sw_c_node: Node = sws_lab_c[0]
		var sw_p_node: Node = sws_lab_p[0]
		sw_c_node.connect("toggled", func(is_on: bool) -> void:
			if is_instance_valid(sw_p_node):
				sw_p_node.call("set_manual_on", is_on)
				_apply_night_dimming()
		)
		sw_p_node.connect("toggled", func(is_on: bool) -> void:
			if is_instance_valid(sw_c_node):
				sw_c_node.call("set_manual_on", is_on)
				_apply_night_dimming()
		)

	var fx_storm := _ceiling_panel_fixture(down_root, Vector3(-8.85, b_fix_y, 2.95), Vector2(0.95, 0.36), 1.15, 6.5, storm_warm)
	var fx_med := _ceiling_panel_fixture(down_root, Vector3(-4.55, b_fix_y, 2.95), Vector2(1.25, 0.44), 1.50, 6.8, clean_5500k if is_h1 else warm_5500k)
	var fx_st_w := _ceiling_panel_fixture(down_root, Vector3(1.80, b_fix_y, 3.15), Vector2(1.35, 0.42), 1.45, 8.0, warm_5500k)
	var fx_st_e := _ceiling_panel_fixture(down_root, Vector3(8.00, b_fix_y, 3.15), Vector2(1.35, 0.42), 1.45, 8.0, warm_5500k)
	var sws_storm := _add_switch_panel(down_root, Vector3(-8.05, -1.33, 0.955), 0.0, "STORM HAVEN", [{"label": "STORM HAVEN", "fx": fx_storm}])
	var sw_n01_lbl := "LAB N-01" if empty_block2 else ("MEDICAL" if is_h1 else ("HUMAN FACTORS" if is_h3 else "PETROLOGY LAB"))
	# H1 Trauma Medbay M-01 starts ON; H2/H3 & empty Block 2 N-01 labs start OFF by default
	var sws_med := _add_switch_panel(down_root, Vector3(-3.70, -1.33, 0.955), 0.0, sw_n01_lbl, [{"label": sw_n01_lbl, "fx": fx_med}], is_h1 and not empty_block2)
	var sws_storage := _add_switch_panel(down_root, Vector3(-2.245, -1.33, 2.60), PI * 0.5, "STORAGE", [
		{"label": "STORAGE W", "fx": fx_st_w},
		{"label": "STORAGE E", "fx": fx_st_e},
	])

	# --- DYNAMIC SHADOW-CASTING STAIRWELL PORTAL BOUNCE (ZERO WALL/FLOOR LEAKAGE!) ---
	# Driven in real time by actual lit lights on the opposite floor: softly pours warm
	# terracotta-bounced indirect light up/down the open staircase while respecting every solid wall & closed door.
	var stair_from_basement := [
		[fx_sp2["light"], 1.0],
		[fx_sp3["light"], 1.0],
		[fx_st_w["light"], 0.9],
		[fx_sp1["light"], 0.25],
		[fx_sp4["light"], 0.25],
		[fx_st_e["light"], 0.35],
	]
	var stair_from_living := [
		[fx_center["light"], 1.2],
		[fx_w_common["light"], 0.65],
		[fx_dining["light"], 0.50],
		[fx_lounge["light"], 0.25],
		[fx_teleops["light"], 0.20],
		[fx_kitchen["light"], 0.20],
	]
	var bounce_tint := Color(1.0, 0.87, 0.74) # warm reflected lavacrete bounce color
	var bounce_up := _omni_fixture_light(up_root, Vector3(0.35, 1.32, STAIR_Z), 14.5, 0.0, bounce_tint)
	bounce_up.omni_attenuation = 1.15
	bounce_up.shadow_blur = 1.6
	var bounce_down := _omni_fixture_light(down_root, Vector3(0.45, -0.78, STAIR_Z), 11.5, 0.0, bounce_tint)
	bounce_down.omni_attenuation = 1.15
	bounce_down.shadow_blur = 1.6
	_stair_bounces.append({
		"hab": hab_root.name,
		"up": bounce_up,
		"down": bounce_down,
		"from_basement": stair_from_basement,
		"from_living": stair_from_living,
	})

	# --- PER-ROOM CHEAP AMBIENT BOUNCE VOLUMES (ReflectionProbe ambient boxes) ---
	# Sized strictly inside each room's 30 cm printed wall centerlines (blend_distance=0.06) so
	# ambient bounce fills shadows cleanly without bleeding into adjacent dark rooms or outside roofs.
	var up_y0 := 0.06 # 13 cm below living floor top (+0.19), 21 cm above basement ceiling (-0.15)
	var up_y1 := 2.74 # strictly beneath exterior roof top (>= 2.93 m) across all eaves so night roof stays dark
	var dn_y0 := BASEMENT_Y + FLOOR_T * 0.5 - 0.06 # -2.74 m
	var dn_y1 := BASEMENT_CEIL_Y + 0.06 # -0.09 m (28 cm below living floor top)

	var amb_berth := Color(1.0, 0.87, 0.74)
	var amb_common := Color(1.0, 0.91, 0.80)
	var amb_hyg := Color(1.0, 0.94, 0.88)
	var amb_airlock := Color(0.92, 0.96, 1.0)
	var amb_lab := Color(0.96, 0.93, 0.89)
	var amb_player := Color(0.95, 0.96, 0.92)
	var amb_med := Color(0.95, 0.98, 0.98)
	var amb_storm := Color(1.0, 0.88, 0.75)

	var hab_tag := hab_root.name

	# Living deck closed small rooms (binary on/off; Hygiene scales across vanity/shower/toilet)
	var z_b1 := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_Berth1", -11.07, -4.68, up_y0, up_y1, -5.17, -2.555, amb_berth)],
		[[fx_b1["light"], 1.0]], 0.24, 1.0, true, hab_tag, "berth1"
	)
	var z_b2 := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_Berth2", -11.07, -4.68, up_y0, up_y1, -2.395, 0.22, amb_berth)],
		[[fx_b2["light"], 1.0]], 0.24, 1.0, true, hab_tag, "berth2"
	)
	var z_b3 := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_Berth3", 4.68, 11.07, up_y0, up_y1, -5.17, -2.555, amb_berth)],
		[[fx_b3["light"], 1.0]], 0.24, 1.0, true, hab_tag, "berth3"
	)
	var z_b4 := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_Berth4", 4.68, 11.07, up_y0, up_y1, -2.395, 0.22, amb_berth)],
		[[fx_b4["light"], 1.0]], 0.24, 1.0, true, hab_tag, "berth4"
	)
	var z_hw := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_HallW", -4.52, -2.23, up_y0, up_y1, -5.17, 0.28, amb_common)],
		[[fx_whall["light"], 1.0]], 0.22, 1.0, true, hab_tag, "hall_w"
	)
	var z_he := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_HallE", 2.23, 4.52, up_y0, up_y1, -5.17, 0.28, amb_common)],
		[[fx_ehall["light"], 1.0]], 0.22, 1.0, true, hab_tag, "hall_e"
	)
	var z_hyg_w := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_HygieneW", -2.07, -0.08, up_y0, up_y1, -5.17, 0.22, amb_hyg)],
		[[fx_hyg_w["light"], 1.0], [fx_shw_w["light"], 0.5], [fx_toi_w["light"], 0.5]], 0.26, 0.80, true, hab_tag, "hygiene_w"
	)
	var z_hyg_e := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_HygieneE", 0.08, 2.07, up_y0, up_y1, -5.17, 0.22, amb_hyg)],
		[[fx_hyg_e["light"], 1.0], [fx_shw_e["light"], 0.5], [fx_toi_e["light"], 0.5]], 0.26, 0.80, true, hab_tag, "hygiene_e"
	)

	# Pressurized EVA Airlock chamber ambient volume (inherits spill from Common via inner hatch or Mars daylight via outer hatch)
	var airlock_ctrl: Node = _cur_hab_doors.get("airlock", null)
	var airlock_lights: Array = []
	if airlock_ctrl != null and airlock_ctrl.has_method("get_chamber_light"):
		var cl: Light3D = airlock_ctrl.call("get_chamber_light") as Light3D
		if cl != null:
			airlock_lights.append([cl, 1.0])
	var z_airlock := _register_ambient_zone(
		[_add_ambient_probe(up_root, "Amb_Airlock", -1.65, 1.65, up_y0, 2.52, 5.80, 8.40, amb_airlock)],
		airlock_lights, 0.24, 1.0, true, hab_tag, "airlock"
	)

	# Open ground-level common area (main large room; gradual scaling across all 6 switches + inset upper vault fill)
	var amb_common_lo := _add_ambient_probe(up_root, "Amb_CommonMain", -11.07, 11.07, up_y0, up_y1, 0.38, 5.57, amb_common)
	var amb_common_hi := _add_ambient_probe(up_root, "Amb_CommonVault", -5.20, 5.20, 2.70, 3.45, 0.45, 3.20, amb_common)
	var z_common := _register_ambient_zone(
		[amb_common_lo, amb_common_hi],
		[
			[fx_teleops["light"], 1.0],
			[fx_lounge["light"], 1.0],
			[fx_w_common["light"], 1.0],
			[fx_center["light"], 1.35],
			[fx_dining["light"], 1.0],
			[fx_kitchen["light"], 1.0],
		],
		0.28,
		0.85,
		false,
		hab_tag,
		"common"
	)

	# Basement closed small rooms (binary on/off)
	var z_lab_a := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_LabA", -11.07, -5.655, dn_y0, dn_y1, -5.17, -0.88, amb_lab)],
		[[fx_lab_a["light"], 1.0]], 0.24, 1.0, true, hab_tag, "lab_a"
	)
	var z_lab_b := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_LabB", -5.495, -0.08, dn_y0, dn_y1, -5.17, -0.88, amb_lab)],
		[[fx_lab_b["light"], 1.0]], 0.24, 1.0, true, hab_tag, "lab_b"
	)
	# Unified double-width B-03+B-04 Executive Suite across ALL 3 habs (seamless 6 cm probe overlap at x=5.575, zero seam!)
	var suite_amb_col := amb_player if is_player_hab else amb_lab
	var suite_amb_max := 0.28 if is_player_hab else 0.26
	var suite_lights := [[fx_lab_c["light"], 1.0], [fx_lab_p["light"], 1.0]]
	var z_lab_c := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_LabC", 0.08, 5.635, dn_y0, dn_y1, -5.17, -0.88, suite_amb_col)],
		suite_lights, suite_amb_max, 1.0, true, hab_tag, "lab_c"
	)
	var z_player_lab := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_PlayerLab", 5.515, 11.07, dn_y0, dn_y1, -5.17, -0.88, suite_amb_col)],
		suite_lights, suite_amb_max, 1.0, true, hab_tag, "player_lab"
	)
	var z_storm := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_StormHaven", -11.07, -6.78, dn_y0, dn_y1, 0.88, 5.57, amb_storm)],
		[[fx_storm["light"], 1.0]], 0.22, 1.0, true, hab_tag, "storm_haven"
	)
	var z_med := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_Medical", -6.62, -2.48, dn_y0, dn_y1, 0.88, 5.57, amb_med if is_h1 else amb_lab)],
		[[fx_med["light"], 1.0]], 0.28 if is_h1 else 0.24, 1.0, true, hab_tag, "medical"
	)

	# Open main basement zone: Spine + Open Shared Storage (gradual scaling across switches)
	var z_spine := _register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_BasementSpine", -11.07, 11.07, dn_y0, dn_y1, -0.72, 0.72, amb_lab)],
		[
			[fx_sp1["light"], 1.0],
			[fx_sp2["light"], 1.0],
			[fx_sp3["light"], 1.0],
			[fx_sp4["light"], 1.0],
			[fx_st_w["light"], 0.45],
			[fx_st_e["light"], 0.35],
		],
		0.26,
		0.85,
		false,
		hab_tag,
		"basement_spine"
	)
	_register_ambient_zone(
		[_add_ambient_probe(down_root, "Amb_BasementStorage", -2.32, 11.07, dn_y0, dn_y1, 0.72, 5.57, amb_lab)],
		[
			[fx_st_w["light"], 1.2],
			[fx_st_e["light"], 1.2],
			[fx_sp2["light"], 0.25],
			[fx_sp3["light"], 0.35],
			[fx_sp4["light"], 0.30],
		],
		0.26,
		0.85,
		false,
		hab_tag,
		"basement_storage"
	)

	# Doorway ambient light spill links (~50% of neighbor ambient proportional to live door openness 0..1)
	const SPILL := 0.50
	var d_b1: Node = _cur_hab_doors.get("berth1", null)
	var d_b2: Node = _cur_hab_doors.get("berth2", null)
	var d_b3: Node = _cur_hab_doors.get("berth3", null)
	var d_b4: Node = _cur_hab_doors.get("berth4", null)
	var d_hygw: Node = _cur_hab_doors.get("hygiene_w", null)
	var d_hyge: Node = _cur_hab_doors.get("hygiene_e", null)
	var d_laba: Node = _cur_hab_doors.get("lab_a", null)
	var d_labb: Node = _cur_hab_doors.get("lab_b", null)
	var d_labc: Node = _cur_hab_doors.get("lab_c", null)
	var d_plab: Node = _cur_hab_doors.get("player_lab", null)
	var d_storm: Node = _cur_hab_doors.get("storm_haven", null)
	var d_med: Node = _cur_hab_doors.get("medical", null)

	_add_spill_link(z_hw, z_common, null, "open", SPILL)
	_add_spill_link(z_hw, z_b1, d_b1, "slide", SPILL)
	_add_spill_link(z_hw, z_b2, d_b2, "slide", SPILL)
	_add_spill_link(z_hw, z_hyg_w, d_hygw, "slide", SPILL)

	_add_spill_link(z_he, z_common, null, "open", SPILL)
	_add_spill_link(z_he, z_b3, d_b3, "slide", SPILL)
	_add_spill_link(z_he, z_b4, d_b4, "slide", SPILL)
	_add_spill_link(z_he, z_hyg_e, d_hyge, "slide", SPILL)

	_add_spill_link(z_b1, z_hw, d_b1, "slide", SPILL)
	_add_spill_link(z_b2, z_hw, d_b2, "slide", SPILL)
	_add_spill_link(z_b3, z_he, d_b3, "slide", SPILL)
	_add_spill_link(z_b4, z_he, d_b4, "slide", SPILL)
	_add_spill_link(z_hyg_w, z_hw, d_hygw, "slide", SPILL)
	_add_spill_link(z_hyg_e, z_he, d_hyge, "slide", SPILL)

	_add_spill_link(z_airlock, z_common, airlock_ctrl, "inner", SPILL)
	_add_spill_link(z_airlock, null, airlock_ctrl, "outer", SPILL, "exterior_daylight")

	_add_spill_link(z_lab_a, z_spine, d_laba, "slide", SPILL)
	_add_spill_link(z_lab_b, z_spine, d_labb, "slide", SPILL)
	# Unified 10.85 m B-03+B-04 Executive Suite across ALL 3 habs: BOTH spine doors spill cleanly across the full bay!
	_add_spill_link(z_lab_c, z_spine, d_labc, "slide", SPILL)
	_add_spill_link(z_lab_c, z_spine, d_plab, "slide", SPILL)
	_add_spill_link(z_player_lab, z_spine, d_plab, "slide", SPILL)
	_add_spill_link(z_player_lab, z_spine, d_labc, "slide", SPILL)
	_add_spill_link(z_storm, z_spine, d_storm, "slide", SPILL)
	_add_spill_link(z_med, z_spine, d_med, "slide", SPILL)

	for door_node in _cur_hab_doors.values():
		if door_node is Node and (door_node as Node).has_signal("openness_changed"):
			var cb := Callable(self, "_on_door_openness_changed")
			if not (door_node as Node).is_connected("openness_changed", cb):
				(door_node as Node).connect("openness_changed", cb)
	_hab_doors[hab_tag] = _cur_hab_doors.duplicate()

	# Register every Block 1 room for occupancy-aware virtual/rendered lighting (Item 1a; empty Block 2 habs have no NPC residents)
	if not empty_block2:
		var hx_o := hab_root.position.x
		_register_occupancy_room(hab_tag, "berth1", hx_o, Vector3(-11.0, -0.10, -5.1), Vector3(-4.6, 3.60, -2.475), [d_b1], [Vector3(hx_o - 4.60, 1.2, -3.375)], sws_b1, false)
		_register_occupancy_room(hab_tag, "berth2", hx_o, Vector3(-11.0, -0.10, -2.475), Vector3(-4.6, 3.60, 0.30), [d_b2], [Vector3(hx_o - 4.60, 1.2, -0.60)], sws_b2, false)
		_register_occupancy_room(hab_tag, "berth3", hx_o, Vector3(4.6, -0.10, -5.1), Vector3(11.0, 3.60, -2.475), [d_b3], [Vector3(hx_o + 4.60, 1.2, -3.375)], sws_b3, false)
		_register_occupancy_room(hab_tag, "berth4", hx_o, Vector3(4.6, -0.10, -2.475), Vector3(11.0, 3.60, 0.30), [d_b4], [Vector3(hx_o + 4.60, 1.2, -0.60)], sws_b4, false)
		_register_occupancy_room(hab_tag, "hygiene_w", hx_o, Vector3(-2.15, -0.10, -5.1), Vector3(0.0, 3.60, 0.30), [d_hygw], [Vector3(hx_o - 2.15, 1.2, -2.25)], sws_hyg_w, false)
		_register_occupancy_room(hab_tag, "hygiene_e", hx_o, Vector3(0.0, -0.10, -5.1), Vector3(2.15, 3.60, 0.30), [d_hyge], [Vector3(hx_o + 2.15, 1.2, -2.25)], sws_hyg_e, false)
		_register_occupancy_room(hab_tag, "hall_w", hx_o, Vector3(-4.6, -0.10, -5.1), Vector3(-2.15, 3.60, 0.30), [], [], sws_whall, true)
		_register_occupancy_room(hab_tag, "hall_e", hx_o, Vector3(2.15, -0.10, -5.1), Vector3(4.6, 3.60, 0.30), [], [], sws_ehall, true)
		_register_occupancy_room(hab_tag, "common", hx_o, Vector3(-11.0, -0.10, 0.30), Vector3(11.0, 3.60, 5.50), [], [], sws_common, true)
		_register_occupancy_room(hab_tag, "lab_a", hx_o, Vector3(-11.0, -3.00, -5.1), Vector3(-5.575, -0.10, -0.80), [d_laba], [Vector3(hx_o - 8.36, -1.5, -0.80)], sws_lab_a, false)
		_register_occupancy_room(hab_tag, "lab_b", hx_o, Vector3(-5.575, -3.00, -5.1), Vector3(0.0, -0.10, -0.80), [d_labb], [Vector3(hx_o - 2.79, -1.5, -0.80)], sws_lab_b, false)
		# Unified double-width B-03+B-04 Executive Suite across ALL 3 habs: opening EITHER door or entering either half lights the unified bay!
		var suite_doors := [d_labc, d_plab]
		var suite_dpos := [Vector3(hx_o + 2.79, -1.5, -0.80), Vector3(hx_o + 8.36, -1.5, -0.80)]
		_register_occupancy_room(hab_tag, "lab_c", hx_o, Vector3(0.0, -3.00, -5.1), Vector3(11.0, -0.10, -0.80), suite_doors, suite_dpos, sws_lab_c, false, [hab_tag + ":player_lab"])
		_register_occupancy_room(hab_tag, "player_lab", hx_o, Vector3(0.0, -3.00, -5.1), Vector3(11.0, -0.10, -0.80), suite_doors, suite_dpos, sws_lab_p, false, [hab_tag + ":lab_c"])
		_register_occupancy_room(hab_tag, "storm_haven", hx_o, Vector3(-11.0, -3.00, 0.80), Vector3(-6.7, -0.10, 5.50), [d_storm], [Vector3(hx_o - 8.85, -1.5, 0.80)], sws_storm, false)
		_register_occupancy_room(hab_tag, "medical", hx_o, Vector3(-6.7, -3.00, 0.80), Vector3(-2.4, -0.10, 5.50), [d_med], [Vector3(hx_o - 4.55, -1.5, 0.80)], sws_med, false, [], is_h1)
		_register_occupancy_room(hab_tag, "basement_spine", hx_o, Vector3(-11.0, -3.00, -0.80), Vector3(11.0, -0.10, 0.80), [], [], sws_spine, true)
		_register_occupancy_room(hab_tag, "basement_storage", hx_o, Vector3(-2.4, -3.00, 0.80), Vector3(11.0, -0.10, 5.50), [], [], sws_storage, true)

	# Reparent OmniLight3D nodes into per-floor spatial cull groups (keeps switches, diffusers & probes untouched
	# while allowing zero-cost GPU culling of hidden distant/underground habs so the shadow atlas never overflows).
	var up_lights_root := Node3D.new()
	up_lights_root.name = "UpstairsLightsCullGroup"
	up_root.add_child(up_lights_root)
	for ch in up_root.get_children():
		if ch is Light3D:
			ch.reparent(up_lights_root, false)

	var dn_lights_root := Node3D.new()
	dn_lights_root.name = "BasementLightsCullGroup"
	down_root.add_child(dn_lights_root)
	for ch in down_root.get_children():
		if ch is Light3D:
			ch.reparent(dn_lights_root, false)

	_hab_light_groups.append({
		"hab": hab_tag,
		"hab_root": hab_root,
		"hab_x": hab_root.position.x,
		"is_block2": empty_block2,
		"up_lights": up_lights_root,
		"dn_lights": dn_lights_root,
		"airlock_ctrl": _cur_hab_doors.get("airlock", null),
		"tunnel_w_door": _cur_hab_doors.get("tunnel_w", null),
		"tunnel_e_door": _cur_hab_doors.get("tunnel_e", null),
		"basement_node": down_parent if empty_block2 else hab_root.get_node_or_null("H2_Basement"),
		"stair_node": null if empty_block2 else hab_root.get_node_or_null("StairStack"),
		"roof_node": hab_root.get_node_or_null("RoofShell") if empty_block2 else hab_root.get_node_or_null("H2_Roof"),
		"living_node": up_parent if empty_block2 else hab_root.get_node_or_null("H2_Living"),
		"liv_int_ready": false,
		"liv_int_children": [],
	})

	_apply_night_dimming()
	_batch_static_boxes(up_root)
	_batch_static_boxes(down_root)

func _add_hygiene_soft_ambient_fill(parent_light: Light3D, room_center: Vector3, col: Color) -> void:
	## Strictly-contained non-shadow bounce fill inside each hygiene pod (omni_range=1.05 m < 1.075 m
	## corridor wall & 1.225 m shared wet wall -> zero wall bleed, zero extra shadow-atlas slots!).
	## Also casts a crisp specular highlight across the polished aerospace stainless-steel vanity mirror.
	var fill := OmniLight3D.new()
	fill.name = "HygieneSoftBounceFill"
	fill.shadow_enabled = false
	fill.omni_range = 1.05
	fill.omni_attenuation = 1.10
	fill.light_color = col
	fill.light_energy = 0.0
	fill.light_specular = 0.65
	fill.distance_fade_enabled = true
	fill.distance_fade_begin = 14.0
	fill.distance_fade_length = 3.0
	fill.position = room_center - parent_light.position
	parent_light.add_child(fill)
	_dimmable_fixtures.append({
		"light": fill,
		"base_energy": 0.44,
		"diffusers": [],
		"parent_gated": true,
		"hab": _cur_hab_tag,
	})

func _add_ambient_probe(
	parent: Node3D,
	probe_name: String,
	x0: float,
	x1: float,
	y0: float,
	y1: float,
	z0: float,
	z1: float,
	col: Color
) -> ReflectionProbe:
	## Zero-steady-state-cost interior ReflectionProbe ambient bounce volume bounded to a room/zone.
	## Primes strictly while ON-SCREEN for 2 real frames (so Forward+ always allocates its reflection
	## atlas slot before locking UPDATE_ONCE — never dropped off-screen behind a FIFO queue!).
	var rp := ReflectionProbe.new()
	rp.name = probe_name
	rp.position = Vector3((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)
	rp.size = Vector3(maxf(0.1, x1 - x0), maxf(0.1, y1 - y0), maxf(0.1, z1 - z0))
	rp.interior = true
	rp.update_mode = ReflectionProbe.UPDATE_ONCE
	rp.cull_mask = 1 << 19 # empty unused layer 20 (zero geometry drawn during staggered atlas prime)
	rp.enable_shadows = false
	rp.max_distance = 0.0
	rp.intensity = 1.0 # Godot 4.8 Forward+ scales ambient_color_energy by intensity (cull_mask is empty layer 20, so specular stays pure black)
	rp.ambient_mode = ReflectionProbe.AMBIENT_COLOR
	rp.ambient_color = col
	rp.ambient_color_energy = 0.0
	rp.blend_distance = 0.06
	rp.box_projection = false
	rp.set_meta("_primed", false)
	parent.add_child(rp)

	var notifier := VisibleOnScreenNotifier3D.new()
	notifier.aabb = AABB(-rp.size * 0.5, rp.size)
	rp.add_child(notifier)
	rp.set_meta("_vis_notifier", notifier)
	notifier.screen_entered.connect(_request_probe_prime.bind(rp))
	return rp

func _request_probe_prime(rp: ReflectionProbe) -> void:
	if not is_instance_valid(rp):
		return
	if bool(rp.get_meta("_primed", false)):
		return
	if _priming_probe == rp or _probe_prime_queue.has(rp):
		return
	_probe_prime_queue.append(rp)

func _is_probe_on_screen(rp: ReflectionProbe) -> bool:
	if not is_instance_valid(rp):
		return false
	var vp := get_viewport()
	var cam := vp.get_camera_3d() if vp != null else null
	if cam != null:
		var rel := (cam.global_position - rp.global_position).abs()
		var half := rp.size * 0.5 + Vector3(0.25, 0.25, 0.25)
		if rel.x <= half.x and rel.y <= half.y and rel.z <= half.z:
			return true
	var n: Variant = rp.get_meta("_vis_notifier", null)
	if n is VisibleOnScreenNotifier3D and is_instance_valid(n):
		return (n as VisibleOnScreenNotifier3D).is_on_screen()
	return true

func _process(delta: float) -> void:
	_update_hab_light_culling(false)
	update_room_occupancy_lighting(false)
	# Smoothly fold/deploy Hab 1 ISS-inspired gym units (zero cost when stationary)
	if _h1_gym_treadmill_pivot != null and is_instance_valid(_h1_gym_treadmill_pivot):
		var cur_tx := _h1_gym_treadmill_pivot.rotation_degrees.x
		if absf(cur_tx - _h1_gym_treadmill_target_deg) > 0.05:
			_h1_gym_treadmill_pivot.rotation_degrees.x = move_toward(cur_tx, _h1_gym_treadmill_target_deg, 150.0 * delta)
	if _h1_gym_bike_pivot != null and is_instance_valid(_h1_gym_bike_pivot):
		var cur_bx := _h1_gym_bike_pivot.rotation_degrees.x
		if absf(cur_bx - _h1_gym_bike_target_deg) > 0.05:
			_h1_gym_bike_pivot.rotation_degrees.x = move_toward(cur_bx, _h1_gym_bike_target_deg, 150.0 * delta)
	# Stagger ReflectionProbe atlas priming to at most 1 VISIBLE probe at a time.
	# Never locks a probe as primed unless it actually completed 2 real ON-SCREEN frames!
	if _priming_probe != null:
		if not is_instance_valid(_priming_probe):
			_priming_probe = null
		elif _is_probe_on_screen(_priming_probe):
			_priming_frames_left -= 1
			if _priming_frames_left <= 0:
				_priming_probe.update_mode = ReflectionProbe.UPDATE_ONCE
				_priming_probe.set_meta("_primed", true)
				var done_n: Variant = _priming_probe.get_meta("_vis_notifier", null)
				if done_n is VisibleOnScreenNotifier3D and is_instance_valid(done_n):
					(done_n as VisibleOnScreenNotifier3D).queue_free()
				_priming_probe.remove_meta("_vis_notifier")
				_priming_probe = null
		else:
			# Camera looked away before GPU primed this probe -> pause at UPDATE_ONCE & keep queued!
			_priming_probe.update_mode = ReflectionProbe.UPDATE_ONCE
			if not _probe_prime_queue.has(_priming_probe):
				_probe_prime_queue.append(_priming_probe)
			_priming_probe = null
	if _priming_probe == null and not _probe_prime_queue.is_empty():
		var vp_p := get_viewport()
		var cam_p := vp_p.get_camera_3d() if vp_p != null else null
		var cam_pos_p := cam_p.global_position if cam_p != null else Vector3.ZERO
		var best_idx := -1
		var best_score := INF
		var qi := 0
		while qi < _probe_prime_queue.size():
			var cand: ReflectionProbe = _probe_prime_queue[qi] as ReflectionProbe
			if not is_instance_valid(cand) or bool(cand.get_meta("_primed", false)):
				_probe_prime_queue.remove_at(qi)
				continue
			if _is_probe_on_screen(cand):
				var dist_sq := cand.global_position.distance_squared_to(cam_pos_p)
				# Prioritize actively lit/spilled probes (ambient_color_energy > 0.001) closest to the camera
				var score := dist_sq + (0.0 if cand.ambient_color_energy > 0.001 else 100000.0)
				if score < best_score:
					best_score = score
					best_idx = qi
			qi += 1
		if best_idx >= 0:
			var chosen: ReflectionProbe = _probe_prime_queue[best_idx] as ReflectionProbe
			_probe_prime_queue.remove_at(best_idx)
			# Prime on-screen for 2 frames via UPDATE_ALWAYS (requires reflection_size=256 in project.godot)
			# so Forward+ reliably allocates its atlas slot before locking permanently at UPDATE_ONCE.
			chosen.update_mode = ReflectionProbe.UPDATE_ALWAYS
			_priming_probe = chosen
			_priming_frames_left = 2

func _update_hab_light_culling(force: bool = false) -> void:
	## Spatial light & sealed-hab geometry culling:
	## 1. Hides distant/non-current hab OmniLight3Ds (including AirlockController lights) and opposite-floor
	##    basement lights when far from the stairwell on Living level, keeping active SHADOW_CUBE count lean.
	## 2. When strictly inside a sealed windowless hab (and NOT in F4/F5 cutaway or near/inside an airlock
	##    or open tunnel door), hides MarsGround (1.95M unseen rocks/terrain), MarsSurfaceInfrastructure,
	##    and non-current Block 1 habs/tunnels — eliminating the 111.6M-tri unseen exterior rock shadow blast
	##    with ZERO pop-in and ZERO physics collision changes!
	if _hab_light_groups.is_empty():
		return
	var vp := get_viewport()
	var cam := vp.get_camera_3d() if vp != null else null
	if cam == null:
		return
	var cam_pos := cam.global_position
	var cutaway_changed := false
	for g: Dictionary in _hab_light_groups:
		var is_b2_chk := bool(g.get("is_block2", false))
		var rn: Node3D = g["roof_node"] as Node3D
		var ln: Node3D = g["living_node"] as Node3D
		var bn: Node3D = g.get("basement_node", null) as Node3D
		var hr: Node3D = g.get("hab_root", null) as Node3D
		var r_hid := rn != null and not rn.visible
		var l_hid := ln != null and not ln.visible
		var b_hid := is_b2_chk and bn != null and not bn.visible
		var h_hid := is_b2_chk and hr != null and not hr.visible
		var r_cnt := int(_block2_roof_panel_counts.get(str(g["hab"]), BLOCK2_ROOF_PANEL_COUNT))
		var air_c: Node = g["airlock_ctrl"] as Node
		var air_open := air_c != null and (float(air_c.call("get_inner_openness")) > 0.005 or float(air_c.call("get_outer_openness")) > 0.005)
		var tw_c: Node = g["tunnel_w_door"] as Node
		var te_c: Node = g["tunnel_e_door"] as Node
		var tun_open := (tw_c != null and float(tw_c.call("get_openness")) > 0.005) or (te_c != null and float(te_c.call("get_openness")) > 0.005)
		if r_hid != bool(g.get("_prev_r_hid", false)) or l_hid != bool(g.get("_prev_l_hid", false)) or b_hid != bool(g.get("_prev_b_hid", false)) or h_hid != bool(g.get("_prev_h_hid", false)) or r_cnt != int(g.get("_prev_r_cnt", BLOCK2_ROOF_PANEL_COUNT)) or air_open != bool(g.get("_prev_air_open", false)) or tun_open != bool(g.get("_prev_tun_open", false)):
			g["_prev_r_hid"] = r_hid
			g["_prev_l_hid"] = l_hid
			g["_prev_b_hid"] = b_hid
			g["_prev_h_hid"] = h_hid
			g["_prev_r_cnt"] = r_cnt
			g["_prev_air_open"] = air_open
			g["_prev_tun_open"] = tun_open
			cutaway_changed = true
	if not force and not _cull_dirty and not cutaway_changed and cam_pos.distance_squared_to(_last_cull_cam_pos) < 0.0144:
		return
	_last_cull_cam_pos = cam_pos
	_cull_dirty = false

	var inside_sealed_hab := false
	var any_cutaway := false
	var in_any_airlock := false
	var any_outer_airlock_open := false
	var active_hab_tag := ""
	var visible_b1_habs: Dictionary = {}
	var b1_show_liv_int: Dictionary = {}
	var b1_show_bsmt_geom: Dictionary = {}

	for g: Dictionary in _hab_light_groups:
		var hab_tag: String = str(g["hab"])
		var hr: Node3D = g.get("hab_root", null) as Node3D
		var is_b2 := bool(g.get("is_block2", false))
		var up_grp: Node3D = g["up_lights"] as Node3D
		var dn_grp: Node3D = g["dn_lights"] as Node3D
		var air_ctrl: Node = g["airlock_ctrl"] as Node
		var air_lt: OmniLight3D = air_ctrl.call("get_chamber_light") as OmniLight3D if (air_ctrl != null and air_ctrl.has_method("get_chamber_light")) else null
		var hab_built := (not is_b2) or (hr == null or hr.visible)
		var unpowered := bool(_unpowered_habs.get(hab_tag, false))

		if not is_b2 and (bool(g.get("_prev_r_hid", false)) or bool(g.get("_prev_l_hid", false))):
			any_cutaway = true

		if not hab_built or unpowered:
			if up_grp != null and up_grp.visible:
				up_grp.visible = false
			if dn_grp != null and dn_grp.visible:
				dn_grp.visible = false
			if air_lt != null and air_lt.visible:
				air_lt.visible = false
			continue

		var lp := hr.to_local(cam_pos) if hr != null else Vector3(cam_pos.x - float(g["hab_x"]), cam_pos.y, cam_pos.z)
		var adx := absf(lp.x)
		var in_footprint := (adx <= 11.45 and lp.z >= -5.55 and lp.z <= 5.95)
		var below_roof := false
		if in_footprint:
			var roof_ceil := _roof_inner_y(clampf(lp.x, H2_X0 - WALL_T, H2_X1 + WALL_T), clampf(lp.z, H2_Z0 - WALL_T, H2_Z1 + WALL_T))
			below_roof = lp.y < roof_ceil + 0.08
		var in_hab_interior := in_footprint and below_roof and lp.y >= -3.10
		var in_airlock := (adx <= 2.10 and lp.z >= 5.50 and lp.z <= 8.55 and lp.y >= -0.20 and lp.y <= 2.65)
		var inner_open := air_ctrl != null and float(air_ctrl.call("get_inner_openness")) > 0.005
		var outer_open := air_ctrl != null and float(air_ctrl.call("get_outer_openness")) > 0.005
		var near_open_airlock := inner_open and adx <= 5.5 and lp.z >= 5.5 and lp.z <= 13.5 and lp.y <= 3.5

		if in_airlock:
			in_any_airlock = true
		if outer_open and (in_hab_interior or in_airlock):
			any_outer_airlock_open = true

		var tw: Node = g["tunnel_w_door"] as Node
		var te: Node = g["tunnel_e_door"] as Node
		var in_tunnel_y := lp.y >= -3.10 and lp.y <= -0.15
		var in_adj_tunnel := in_tunnel_y and absf(lp.z) <= 2.2 and (
			(lp.x < -10.8 and lp.x > -16.0 and tw != null) or (lp.x > 10.8 and lp.x < 16.0 and te != null)
		)
		var open_tunnel_near := in_tunnel_y and absf(lp.z) <= 2.2 and adx <= 19.5 and (
			(lp.x < 0.0 and tw != null and float(tw.call("get_openness")) > 0.005)
			or (lp.x > 0.0 and te != null and float(te.call("get_openness")) > 0.005)
		)

		var roof_hidden := bool(g.get("_prev_r_hid", false))
		var living_hidden := bool(g.get("_prev_l_hid", false))

		var show_up := in_hab_interior or in_airlock or near_open_airlock or (not is_b2 and roof_hidden and not living_hidden)
		var show_dn := in_hab_interior or in_adj_tunnel or open_tunnel_near or (not is_b2 and living_hidden)

		# Smart opposite-floor shadow light culling: when strictly on Living floor and >3.5 m from the
		# stairwell opening (0.0, 1.35), cull basement shadow OmniLights (zero pop-in at stairs, -0.7 ms!).
		if show_dn and in_hab_interior and not is_b2 and not any_cutaway and not in_adj_tunnel and not open_tunnel_near:
			var stair_dist_sq := lp.x * lp.x + (lp.z - 1.35) * (lp.z - 1.35)
			if lp.y >= 0.05 and stair_dist_sq > 12.25:
				show_dn = false

		if is_b2:
			show_up = show_up and not living_hidden
			show_dn = show_dn and not bool(g.get("_prev_b_hid", false))

		if up_grp != null and up_grp.visible != show_up:
			up_grp.visible = show_up
		if dn_grp != null and dn_grp.visible != show_dn:
			dn_grp.visible = show_dn

		# Check sealed interior status for exterior/neighbor-hab geometry & directional light culling
		if adx <= 11.15 and lp.z >= -5.25 and lp.z <= 5.65:
			var roof_ceil_s := _roof_inner_y(clampf(lp.x, H2_X0 - WALL_T, H2_X1 + WALL_T), clampf(lp.z, H2_Z0 - WALL_T, H2_Z1 + WALL_T))
			if lp.y >= -3.10 and lp.y < roof_ceil_s + 0.05:
				if is_b2:
					var liv_ok := not living_hidden
					var bsmt_ok := not bool(g.get("_prev_b_hid", false))
					var roof_sealed := (not roof_hidden) and (int(_block2_roof_panel_counts.get(hab_tag, 0)) >= BLOCK2_ROOF_PANEL_COUNT)
					if (lp.y < -0.10 and bsmt_ok and liv_ok) or (lp.y >= -0.10 and liv_ok and roof_sealed):
						inside_sealed_hab = true
						active_hab_tag = hab_tag
				else:
					inside_sealed_hab = true
					active_hab_tag = hab_tag

		# Keep current hab & any tunnel-adjacent hab visible when in/approaching a tunnel,
		# and track per-hab indoor living/basement PVS flags so sealed Block 1 interiors
		# (12,000+ unseen meshes behind opaque 30 cm lavacrete walls & underground decks)
		# pay ZERO draw calls and ZERO shadow cost while strictly outdoors on Mars!
		if not is_b2:
			if in_hab_interior or in_airlock or near_open_airlock or in_adj_tunnel or open_tunnel_near:
				visible_b1_habs[hab_tag] = true
			elif in_tunnel_y and absf(lp.z) <= 2.8 and adx <= 22.0:
				visible_b1_habs[hab_tag] = true
			var near_airlock_porthole := adx <= 3.6 and lp.z >= 5.2 and lp.z <= 12.2 and lp.y >= -0.6 and lp.y <= 3.8
			b1_show_liv_int[hab_tag] = in_hab_interior or in_airlock or near_open_airlock or near_airlock_porthole
			b1_show_bsmt_geom[hab_tag] = in_hab_interior or in_adj_tunnel or open_tunnel_near

		# Cull non-current hab AirlockController OmniLights when sealed indoors (show outdoors or in current hab)
		if air_lt != null:
			var near_air_outdoors := (not in_hab_interior) and cam_pos.distance_squared_to(air_lt.global_position) <= 900.0
			var show_air_lt := show_up or (not inside_sealed_hab and near_air_outdoors)
			if air_lt.visible != show_air_lt:
				air_lt.visible = show_air_lt

	# Strictly 3D-bounded to active underground tunnels (Block 1 tunnels + revealed Block 2 tunnels)
	# so low Martian craters (y = -7..-50 m) NEVER lose MarsSun!
	var tj_vis := _block2_tjunction_root != null and is_instance_valid(_block2_tjunction_root) and _block2_tjunction_root.visible
	var in_underground_tunnel := (
		cam_pos.y >= -3.10 and cam_pos.y <= -0.15
		and (
			(absf(cam_pos.z) <= 1.65 and (
				(cam_pos.x >= -19.05 and cam_pos.x <= -10.95)
				or (cam_pos.x >= 10.95 and cam_pos.x <= 19.05)
				or (cam_pos.x >= 40.95 and cam_pos.x <= 49.05)
			))
			or (tj_vis and (
				(cam_pos.x >= 43.35 and cam_pos.x <= 46.65 and cam_pos.z >= -1.65 and cam_pos.z <= 33.00)
				or (cam_pos.x >= 40.95 and cam_pos.x <= 49.05 and cam_pos.z >= 28.35 and cam_pos.z <= 31.65)
			))
			or (_block2_ew_tunnels_visible and absf(cam_pos.z - BLOCK2_HAB_Z) <= 1.65 and (
				(cam_pos.x >= -19.05 and cam_pos.x <= -10.95)
				or (cam_pos.x >= 10.95 and cam_pos.x <= 19.05)
			))
		)
	)

	var show_ext_dir := any_cutaway or (not inside_sealed_hab and not in_underground_tunnel)
	if _ext_dir_lights != null and _ext_dir_lights.visible != show_ext_dir:
		_ext_dir_lights.visible = show_ext_dir
	# Soft atmospheric sky-dome bounce fills (MarsSkyFillSE / MarsSkyFillWSW) only need their
	# 2-split directional shadows when looking into cutaways or open airlock thresholds. Strictly
	# outdoors with sealed habs, primary MarsSun (4-split 180 m CSM) casts all crisp shadows while
	# disabling the 4 redundant diffuse bounce shadow passes saves ~3.3 ms & ~6.4M tris/frame!
	var want_fill_shadows := any_cutaway or in_any_airlock or any_outer_airlock_open
	if _sky_fill_1 != null and _sky_fill_1.shadow_enabled != want_fill_shadows:
		_sky_fill_1.shadow_enabled = want_fill_shadows
	if _sky_fill_2 != null and _sky_fill_2.shadow_enabled != want_fill_shadows:
		_sky_fill_2.shadow_enabled = want_fill_shadows

	# Re-verify AirlockController OmniLights now that final inside_sealed_hab/in_underground_tunnel is known
	for g: Dictionary in _hab_light_groups:
		var air_c2: Node = g["airlock_ctrl"] as Node
		if air_c2 != null and air_c2.has_method("get_chamber_light"):
			var air_lt2: OmniLight3D = air_c2.call("get_chamber_light") as OmniLight3D
			var up_g2: Node3D = g["up_lights"] as Node3D
			if air_lt2 != null:
				var want_air := (up_g2 != null and up_g2.visible) or (show_ext_dir and cam_pos.distance_squared_to(air_lt2.global_position) <= 900.0)
				if air_lt2.visible != want_air:
					air_lt2.visible = want_air

	# Sealed-hab exterior & non-current Block 1 hab/tunnel geometry culling (visual-only; zero physics change!)
	# Immediately unhides MarsGround & MarsSurfaceInfrastructure whenever entering an airlock vestibule,
	# opening an outer hatch, toggling F4/F5 cutaway, or stepping outdoors -> ZERO pop-in!
	var show_ext_geom := show_ext_dir or in_any_airlock or any_outer_airlock_open
	if _mars_ground_root != null and is_instance_valid(_mars_ground_root) and _mars_ground_root.visible != show_ext_geom:
		_mars_ground_root.visible = show_ext_geom
	for ext_ch: Node3D in _ext_surface_infra_children:
		if ext_ch != null and is_instance_valid(ext_ch) and ext_ch.visible != show_ext_geom:
			ext_ch.visible = show_ext_geom

	var cull_other_b1 := _static_shell_baked and (not show_ext_geom) and inside_sealed_hab and (active_hab_tag != "")
	var h2_bsmt_visible := true
	for g: Dictionary in _hab_light_groups:
		if bool(g.get("is_block2", false)):
			continue
		var hr_b1: Node3D = g.get("hab_root", null) as Node3D
		if hr_b1 == null or not is_instance_valid(hr_b1):
			continue
		var htag: String = str(g["hab"])
		var show_hab := (not cull_other_b1) or bool(visible_b1_habs.get(htag, false))
		hr_b1.set_meta("pvs_culled", not show_hab)
		if hr_b1.visible != show_hab:
			hr_b1.visible = show_hab

		# Outdoor sealed-hab interior PVS culling (visual-only; AirlockStatic, AirlockController,
		# ShellProps, baked PrintShellCSG, and H2_Roof remain 100% visible at all times outdoors!).
		if _static_shell_baked:
			if not bool(g.get("liv_int_ready", false)):
				var liv_n: Node3D = g.get("living_node", null) as Node3D
				var int_arr: Array[Node3D] = []
				if liv_n != null and is_instance_valid(liv_n):
					for lch in liv_n.get_children():
						if lch is Node3D and lch.name != "AirlockStatic" and lch.name != "AirlockController":
							int_arr.append(lch as Node3D)
				g["liv_int_children"] = int_arr
				g["liv_int_ready"] = true
			var show_liv_int := any_cutaway or bool(b1_show_liv_int.get(htag, false))
			var show_bsmt_geom := any_cutaway or in_underground_tunnel or bool(b1_show_bsmt_geom.get(htag, false))
			if htag == "H2_PLAYER":
				h2_bsmt_visible = show_hab and show_bsmt_geom
			var int_children: Array = g.get("liv_int_children", []) as Array
			for ich_v in int_children:
				var ich: Node3D = ich_v as Node3D
				if ich != null and is_instance_valid(ich) and ich.visible != show_liv_int:
					ich.visible = show_liv_int
			var bsmt_n: Node3D = g.get("basement_node", null) as Node3D
			if bsmt_n != null and is_instance_valid(bsmt_n) and bsmt_n.visible != show_bsmt_geom:
				bsmt_n.visible = show_bsmt_geom
			var stair_n: Node3D = g.get("stair_node", null) as Node3D
			var show_stair := show_liv_int or show_bsmt_geom
			if stair_n != null and is_instance_valid(stair_n) and stair_n.visible != show_stair:
				stair_n.visible = show_stair

	if _static_shell_baked and _hydro_mgr != null and is_instance_valid(_hydro_mgr) and _hydro_mgr is Node3D:
		var hm3d := _hydro_mgr as Node3D
		if hm3d.visible != h2_bsmt_visible:
			hm3d.visible = h2_bsmt_visible

	for tentry: Dictionary in _block1_tunnels:
		var tnd: Node3D = tentry["node"] as Node3D
		if tnd == null or not is_instance_valid(tnd):
			continue
		var show_tun := true
		if _static_shell_baked and not any_cutaway:
			if cull_other_b1:
				var tx0: float = float(tentry["x0"])
				var tx1: float = float(tentry["x1"])
				var hab_a: String = String(tentry["hab_a"])
				var hab_b: String = String(tentry["hab_b"])
				var adj_to_cur := (hab_a == active_hab_tag) or (hab_b == active_hab_tag)
				var in_bsmt_near := (cam_pos.y < -0.15) and adj_to_cur and (cam_pos.x >= tx0 - 5.0 and cam_pos.x <= tx1 + 5.0)
				show_tun = in_bsmt_near or in_underground_tunnel
			elif not inside_sealed_hab and not in_underground_tunnel:
				# Strictly outdoors: Block 1 circular tunnels are 100% buried underground (y <= -0.16 m)
				show_tun = false
		if tnd.visible != show_tun:
			tnd.visible = show_tun

func _register_ambient_zone(
	probes: Array,
	weighted_lights: Array,
	max_energy: float,
	curve: float = 1.0,
	is_small_room: bool = true,
	hab_name: String = "",
	zone_id: String = ""
) -> Dictionary:
	var base_col := Color.WHITE
	if not probes.is_empty() and probes[0] is ReflectionProbe:
		base_col = (probes[0] as ReflectionProbe).ambient_color
	var zone := {
		"hab": hab_name,
		"id": zone_id,
		"probes": probes,
		"lights": weighted_lights,
		"max_energy": max_energy,
		"curve": curve,
		"is_small_room": is_small_room,
		"base_color": base_col,
		"spill_links": [],
		"own_energy": 0.0,
		"spill_energy": 0.0,
		"effective_energy": 0.0,
	}
	_ambient_zones.append(zone)
	return zone

func _add_spill_link(
	target_zone: Dictionary,
	source_zone: Variant,
	door: Node,
	door_side: String = "slide",
	factor: float = 0.50,
	source_kind: String = ""
) -> void:
	var links: Array = target_zone["spill_links"]
	links.append({
		"source_zone": source_zone,
		"source_kind": source_kind,
		"door": door,
		"door_side": door_side,
		"factor": factor,
	})

func _get_mars_daylight_factor() -> float:
	if mars_clock == null:
		return 0.0
	var elev: float = float(mars_clock.get("sun_elevation_deg"))
	return smoothstep(-2.0, 18.0, elev)

func get_night_dim_factor() -> float:
	## Smooth circadian interior lighting multiplier: 1.0 during Mars day (>= +4 deg),
	## smooth cubic twilight transition across [-6 deg, +4 deg], and 0.50 at night (<= -6 deg).
	if mars_clock == null:
		return 1.0
	var elev: float = float(mars_clock.get("sun_elevation_deg"))
	var day_t := smoothstep(NIGHT_DIM_LOW_ELEV_DEG, NIGHT_DIM_HIGH_ELEV_DEG, elev)
	return lerpf(NIGHT_DIM_MIN, 1.0, day_t)

func _sync_dimmable_fixture_energies(night_dim: float) -> void:
	for entry: Dictionary in _dimmable_fixtures:
		var l: Light3D = entry["light"] as Light3D
		if l != null and is_instance_valid(l):
			var hab_k: String = str(entry.get("hab", ""))
			var unpowered := not hab_k.is_empty() and bool(_unpowered_habs.get(hab_k, false))
			var is_on := (not unpowered) and l.visible
			if is_on and bool(entry.get("parent_gated", false)) and l.get_parent() is Node3D:
				is_on = (l.get_parent() as Node3D).visible
			l.light_energy = float(entry["base_energy"]) * night_dim if is_on else 0.0
			for d: Dictionary in entry["diffusers"]:
				var dm: StandardMaterial3D = d["mat"] as StandardMaterial3D
				if dm != null:
					dm.emission_energy_multiplier = float(d["base_emission"]) * night_dim if is_on else 0.0
	for air: Dictionary in _airlock_dimmables:
		var ctrl: Node = air["ctrl"] as Node
		var cl: Light3D = air["light"] as Light3D
		var tm: StandardMaterial3D = air["tube_mat"] as StandardMaterial3D
		if ctrl == null or not is_instance_valid(ctrl) or cl == null or not is_instance_valid(cl):
			continue
		var air_hab: String = str(air.get("hab", ""))
		if not air_hab.is_empty() and bool(_unpowered_habs.get(air_hab, false)):
			cl.light_energy = 0.0
			if tm != null:
				tm.emission_energy_multiplier = 0.0
			continue
		var st: int = int(ctrl.get("state"))
		if st == 0: # HAB_PRESSURE
			cl.light_energy = (1.15 * night_dim) if cl.visible else 0.0
			if tm != null:
				tm.emission_energy_multiplier = (1.75 * night_dim) if cl.visible else 0.0
		elif st == 2: # MARS_AMBIENT
			cl.light_energy = (1.05 * night_dim) if cl.visible else 0.0
			if tm != null:
				tm.emission_energy_multiplier = (1.65 * night_dim) if cl.visible else 0.0
	for tm_entry: Dictionary in _tunnel_motions:
		var motion: Node = tm_entry["motion"] as Node
		if motion == null or not is_instance_valid(motion):
			continue
		var lvl: float = float(motion.call("get_level"))
		var on := lvl > 0.001
		for fx: Dictionary in tm_entry["fixtures"]:
			var tl: Light3D = fx["light"] as Light3D
			if tl != null and is_instance_valid(tl):
				tl.visible = on
				tl.light_energy = float(fx["base_energy"]) * lvl * night_dim if on else 0.0
			for d: Dictionary in fx["diffusers"]:
				var dm: StandardMaterial3D = d["mat"] as StandardMaterial3D
				if dm != null:
					dm.emission_enabled = on
					dm.emission_energy_multiplier = float(d["base_emission"]) * lvl * night_dim if on else 0.0

func _apply_night_dimming() -> void:
	var night_dim := get_night_dim_factor()
	_last_night_dim = night_dim
	_sync_dimmable_fixture_energies(night_dim)
	_update_stair_bounce()
	_update_ambient_zones(false)

func _sync_ground_haze() -> void:
	if _mars_ground_mat == null or mars_clock == null:
		return
	var elev: float = float(mars_clock.get("sun_elevation_deg"))
	var day_t := smoothstep(-2.0, 18.0, elev)
	var twilight_t := smoothstep(-10.0, 0.0, elev) * (1.0 - smoothstep(4.0, 22.0, elev))
	var sun_dir: Vector3 = mars_clock.call("get_sun_direction")
	_mars_ground_mat.set_shader_parameter("day_t", day_t)
	_mars_ground_mat.set_shader_parameter("twilight_t", twilight_t)
	_mars_ground_mat.set_shader_parameter("sun_direction", sun_dir)

func _on_mars_time_changed(sol: int, _minutes: float) -> void:
	_sync_ground_haze()
	if sol != _h1_safety_last_sol:
		_refresh_h1_safety_board(sol)
	var day_t := _get_mars_daylight_factor()
	var night_dim := get_night_dim_factor()
	var day_changed := absf(day_t - _last_day_t) >= 0.01
	var dim_changed := absf(night_dim - _last_night_dim) >= 0.005
	if day_changed:
		_last_day_t = day_t
	if dim_changed:
		_apply_night_dimming()
	elif day_changed:
		_update_ambient_zones()

func _on_door_openness_changed(_open_t: float = 0.0) -> void:
	_cull_dirty = true
	_occ_dirty = true
	update_room_occupancy_lighting(true)
	_update_ambient_zones()

func _register_occupancy_room(
	hab_name: String,
	zone_id: String,
	hab_x: float,
	local_min: Vector3,
	local_max: Vector3,
	doors: Array,
	door_world_positions: Array,
	switches: Array[Node],
	is_open_zone: bool = false,
	linked_keys: Array = [],
	has_glass_bulkhead: bool = false
) -> void:
	var key := "%s:%s" % [hab_name, zone_id]
	_occupancy_rooms[key] = {
		"hab": hab_name,
		"zone_id": zone_id,
		"hab_x": hab_x,
		"wmin": Vector3(hab_x + local_min.x, local_min.y, local_min.z),
		"wmax": Vector3(hab_x + local_max.x, local_max.y, local_max.z),
		"doors": doors,
		"door_positions": door_world_positions,
		"switches": switches,
		"is_open_zone": is_open_zone,
		"linked_keys": linked_keys,
		"has_glass_bulkhead": has_glass_bulkhead,
	}

func set_npc_room_occupancy(occupied_map: Dictionary) -> void:
	## Called by Hab1CrewRoutines whenever any awake NPC enters/exits a room or transitions to/from Sleeping.
	_npc_room_occupancy = occupied_map.duplicate()
	_occ_dirty = true
	update_room_occupancy_lighting(true)

func is_room_logically_occupied_awake(hab_name: String, zone_id: String) -> bool:
	var key := "%s:%s" % [hab_name, zone_id]
	if int(_npc_room_occupancy.get(key, 0)) > 0:
		return true
	var r: Dictionary = _occupancy_rooms.get(key, {}) as Dictionary
	for lk in r.get("linked_keys", []):
		if int(_npc_room_occupancy.get(str(lk), 0)) > 0:
			return true
	return false

func is_room_rendered_lit(hab_name: String, zone_id: String) -> bool:
	var key := "%s:%s" % [hab_name, zone_id]
	var r: Dictionary = _occupancy_rooms.get(key, {}) as Dictionary
	if r.is_empty():
		return false
	for sw_v in r.get("switches", []):
		if sw_v is Node and is_instance_valid(sw_v):
			var sw := sw_v as Node
			if sw.has_method("is_effectively_on") and bool(sw.call("is_effectively_on")):
				return true
	return false

func _resolve_observer_world_pos() -> Vector3:
	var vp := get_viewport()
	var cam := vp.get_camera_3d() if vp != null else null
	if cam != null and is_instance_valid(cam):
		return cam.global_position
	var wp := get_node_or_null("WalkPlayer") as Node3D
	if wp != null:
		return wp.global_position + Vector3(0.0, 1.5, 0.0)
	return Vector3(1e6, 1e6, 1e6)

func update_room_occupancy_lighting(force: bool = false, observer_pos_override: Variant = null) -> void:
	## Lazy virtual->rendered room lighting (144 Hz safe):
	## Awake NPCs logically light their occupied room, while GPU Light3D / emissive / probe activation
	## stays strictly OFF until the player is inside the room, opening/peering through its door nearby,
	## or viewing an open/glazed room on the same hab floor. Sleeping NPCs NEVER turn lights on.
	if _occupancy_rooms.is_empty():
		return
	var obs_pos: Vector3 = observer_pos_override as Vector3 if observer_pos_override is Vector3 else _resolve_observer_world_pos()
	if not force and not _occ_dirty and obs_pos.distance_squared_to(_last_occ_obs_pos) < 0.0144:
		return
	_last_occ_obs_pos = obs_pos
	_occ_dirty = false

	var any_changed := false
	for key in _occupancy_rooms.keys():
		var r: Dictionary = _occupancy_rooms[key] as Dictionary
		var hab_name: String = str(r["hab"])
		var zone_id: String = str(r["zone_id"])
		var logical_awake := is_room_logically_occupied_awake(hab_name, zone_id)
		var want_npc_lit := false

		if logical_awake:
			var wmin: Vector3 = r["wmin"] as Vector3
			var wmax: Vector3 = r["wmax"] as Vector3
			var hx: float = float(r["hab_x"])
			var same_floor := (obs_pos.y >= wmin.y - 0.15 and obs_pos.y <= wmax.y + 0.15)
			var in_hab_xz := (absf(obs_pos.x - hx) <= 11.45 and obs_pos.z >= -5.55 and obs_pos.z <= 5.95)
			# (a) Observer physically inside room (with 0.35 m doorway threshold margin)
			var inside_room := (
				obs_pos.x >= wmin.x - 0.35 and obs_pos.x <= wmax.x + 0.35
				and obs_pos.y >= wmin.y - 0.10 and obs_pos.y <= wmax.y + 0.10
				and obs_pos.z >= wmin.z - 0.35 and obs_pos.z <= wmax.z + 0.35
			)
			if inside_room:
				want_npc_lit = true
			elif same_floor and in_hab_xz:
				if bool(r.get("is_open_zone", false)):
					want_npc_lit = true
				elif bool(r.get("has_glass_bulkhead", false)) and obs_pos.distance_to((wmin + wmax) * 0.5) <= 6.5:
					want_npc_lit = true
				else:
					# (b) Room door open AND player nearby on the same floor/hab peering in
					var doors: Array = r["doors"] as Array
					var dpos_arr: Array = r["door_positions"] as Array
					for di in range(doors.size()):
						var dn = doors[di]
						if dn is Node and is_instance_valid(dn) and dn.has_method("get_openness"):
							if float(dn.call("get_openness")) > 0.02:
								var dp: Vector3 = dpos_arr[di] as Vector3 if di < dpos_arr.size() else (wmin + wmax) * 0.5
								if obs_pos.distance_to(dp) <= 9.0:
									want_npc_lit = true
									break

		for sw_v in r["switches"]:
			if sw_v is Node and is_instance_valid(sw_v) and (sw_v as Node).has_method("set_npc_lit"):
				if bool((sw_v as Node).call("set_npc_lit", want_npc_lit)):
					any_changed = true

	if any_changed:
		_apply_night_dimming()

func _on_tunnel_motion_changed(_is_lit: bool = false, _level: float = 0.0) -> void:
	_apply_night_dimming()

func _get_link_openness(link: Dictionary) -> float:
	var side: String = str(link.get("door_side", "slide"))
	if side == "open":
		return 1.0
	var door: Node = link.get("door", null) as Node
	if door == null or not is_instance_valid(door):
		return 0.0
	if side == "inner":
		return clampf(float(door.call("get_inner_openness")), 0.0, 1.0)
	if side == "outer":
		return clampf(float(door.call("get_outer_openness")), 0.0, 1.0)
	if door.has_method("get_openness"):
		return clampf(float(door.call("get_openness")), 0.0, 1.0)
	return 0.0

func get_ambient_zone(hab_name: String, zone_id: String) -> Dictionary:
	for z: Dictionary in _ambient_zones:
		if str(z.get("hab", "")) == hab_name and str(z.get("id", "")) == zone_id:
			return z
	return {}

func _update_ambient_zones(sync_fixtures: bool = true) -> void:
	var night_dim := get_night_dim_factor()
	if sync_fixtures:
		_sync_dimmable_fixture_energies(night_dim)
	# Pass 1: Own overhead/fixture ambient lighting for every zone (scaled by circadian night_dim)
	for zone: Dictionary in _ambient_zones:
		var z_hab: String = str(zone.get("hab", ""))
		if not z_hab.is_empty() and bool(_unpowered_habs.get(z_hab, false)):
			zone["own_energy"] = 0.0
			zone["spill_energy"] = 0.0
			zone["effective_energy"] = 0.0
			zone["spill_color"] = zone["base_color"]
			continue
		var sum_w := 0.0
		var max_w := 0.0
		for pair: Array in zone["lights"]:
			var l: Light3D = pair[0]
			var w: float = float(pair[1])
			max_w += w
			if l != null and l.visible and l.light_energy > 0.001:
				if pair.size() >= 3 and float(pair[2]) > 0.001:
					var eff_base := float(pair[2]) * night_dim
					sum_w += w * clampf(l.light_energy / maxf(0.001, eff_base), 0.0, 1.0)
				else:
					sum_w += w
		var frac := clampf(sum_w / maxf(0.001, max_w), 0.0, 1.0)
		var own_e := float(zone["max_energy"]) * pow(frac, float(zone["curve"])) * night_dim if frac > 0.001 else 0.0
		zone["own_energy"] = own_e
		zone["spill_energy"] = 0.0
		zone["effective_energy"] = own_e
		zone["spill_color"] = zone["base_color"]

	# Pass 2: Doorway ambient light spill for enclosed small rooms (~50% of neighbor ambient * door openness)
	# Two relaxation passes handle 2-hop corridor attenuation (e.g. Common -> Hall -> Berth) cleanly
	var ext_day_e := 0.34 * _get_mars_daylight_factor()
	const EXT_DAY_COL := Color(1.0, 0.84, 0.68)
	for _iter in range(2):
		for zone: Dictionary in _ambient_zones:
			if not bool(zone.get("is_small_room", false)):
				continue
			var best_spill := 0.0
			var best_col: Color = zone["base_color"]
			for link: Dictionary in zone["spill_links"]:
				var open_t := _get_link_openness(link)
				if open_t <= 0.001:
					continue
				var src_e := 0.0
				var src_col: Color = zone["base_color"]
				var src_zone = link.get("source_zone", null)
				if src_zone is Dictionary:
					src_e = float(src_zone["effective_energy"])
					src_col = src_zone["base_color"]
				elif str(link.get("source_kind", "")) == "exterior_daylight":
					src_e = ext_day_e
					src_col = EXT_DAY_COL
				var spill_e := src_e * float(link["factor"]) * open_t
				if spill_e > best_spill:
					best_spill = spill_e
					best_col = src_col
			var own_e: float = float(zone["own_energy"])
			zone["spill_energy"] = best_spill
			zone["spill_color"] = best_col
			zone["effective_energy"] = maxf(own_e, best_spill)

	# Apply final ambient energy & subtly blended spill color to each room's ReflectionProbe(s)
	for zone: Dictionary in _ambient_zones:
		var own_e: float = float(zone["own_energy"])
		var eff_e: float = float(zone["effective_energy"])
		var base_col: Color = zone["base_color"]
		var spill_col: Color = zone.get("spill_color", base_col)
		var col := base_col
		if eff_e > own_e + 0.001:
			var t_col := clampf((eff_e - own_e) / maxf(eff_e, 0.001), 0.0, 1.0)
			col = base_col.lerp(spill_col, t_col)
		for p in zone["probes"]:
			var rp := p as ReflectionProbe
			if rp != null:
				rp.ambient_color_energy = eff_e
				rp.ambient_color = col
				if eff_e > 0.001 and not bool(rp.get_meta("_primed", false)):
					_request_probe_prime(rp)

func _update_stair_bounce() -> void:
	var night_dim := get_night_dim_factor()
	for entry: Dictionary in _stair_bounces:
		var b_up: OmniLight3D = entry["up"]
		var b_down: OmniLight3D = entry["down"]
		var sb_hab: String = str(entry.get("hab", ""))
		if not sb_hab.is_empty() and bool(_unpowered_habs.get(sb_hab, false)):
			if b_up != null:
				b_up.light_energy = 0.0
				b_up.visible = false
			if b_down != null:
				b_down.light_energy = 0.0
				b_down.visible = false
			continue
		if b_up != null:
			var sum_b := 0.0
			var max_b := 0.0
			for pair: Array in entry["from_basement"]:
				var l: Light3D = pair[0]
				var w: float = float(pair[1])
				max_b += w
				if l != null and l.visible:
					sum_b += w
			var frac_b := clampf(sum_b / maxf(0.01, max_b), 0.0, 1.0)
			b_up.light_energy = 0.56 * frac_b * night_dim
			b_up.visible = frac_b > 0.001
		if b_down != null:
			var sum_u := 0.0
			var max_u := 0.0
			for pair: Array in entry["from_living"]:
				var l: Light3D = pair[0]
				var w: float = float(pair[1])
				max_u += w
				if l != null and l.visible:
					sum_u += w
			var frac_u := clampf(sum_u / maxf(0.01, max_u), 0.0, 1.0)
			b_down.light_energy = 0.48 * frac_u * night_dim
			b_down.visible = frac_u > 0.001

func _pendant_fixture(parent: Node3D, pos: Vector3, bar_len: float, energy: float, range_m: float, col: Color, along_z: bool = false) -> Dictionary:
	## Suspended horizontal brushed-aluminum architectural LED bar (E-W or N-S) + 1:1 shadow-casting bulb
	var soffit_y := _roof_inner_y(pos.x, pos.z)
	var py := minf(pos.y, soffit_y - 0.18)
	var bar_pos := Vector3(pos.x, py, pos.z)
	var rod_mat := _mat(Color(0.32, 0.34, 0.37), 0.45)
	for off: float in [-bar_len * 0.36, bar_len * 0.36]:
		var rx := pos.x + (0.0 if along_z else off)
		var rz := pos.z + (off if along_z else 0.0)
		var top_y := _roof_inner_y(rx, rz) + 0.03
		var rod_h := maxf(0.06, top_y - py)
		var rod := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.008
		cm.bottom_radius = 0.008
		cm.height = rod_h
		cm.radial_segments = 8
		rod.mesh = cm
		rod.material_override = rod_mat
		rod.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		rod.position = Vector3(rx, py + rod_h * 0.5, rz)
		parent.add_child(rod)
	var bar_sz := Vector3(0.14, 0.045, bar_len) if along_z else Vector3(bar_len, 0.045, 0.14)
	var diff := _fixture_bar(parent, bar_pos, bar_sz, col, 2.0)
	var l := _omni_fixture_light(parent, bar_pos - Vector3(0.0, 0.10, 0.0), range_m, energy, col)
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _vanity_mirror_fixture(parent: Node3D, wall_pos: Vector3, inward_x: float, len_z: float, energy: float, range_m: float, col: Color) -> Dictionary:
	## Wall-mounted bathroom vanity mirror bar light: brushed-steel backplate, cylindrical standoffs,
	## frosted cylindrical LED diffuser tube + end-caps, and soft front-key OmniLight3D just above mirror
	var steel_m := _pbr_mat("brushed_steel", Color(0.68, 0.71, 0.74))
	var dark_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	# Slim mounting backplate flush on wet wall
	var plate := _prop_pbr_box(Vector3(0.020, 0.056, len_z + 0.04), dark_m, wall_pos + Vector3(inward_x * 0.010, 0.0, 0.0), parent, false, false)
	plate.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	# Twin cylindrical brushed-steel standoff arms
	for sz: float in [-len_z * 0.38, len_z * 0.38]:
		var arm := _prop_cyl(0.009, 0.011, 0.068, steel_m, wall_pos + Vector3(inward_x * 0.040, 0.0, sz), parent, Vector3(0.0, 0.0, PI * 0.5), false, 10)
		arm.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	# Frosted cylindrical LED diffuser tube (per-fixture material so VANITY switch toggles cleanly)
	var diff := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.022
	cm.bottom_radius = 0.022
	cm.height = len_z
	cm.radial_segments = 16
	diff.mesh = cm
	var m := StandardMaterial3D.new()
	m.albedo_color = col.lerp(Color.WHITE, 0.55)
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = 1.85
	m.roughness = 0.24
	diff.material_override = m
	diff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	diff.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	diff.position = wall_pos + Vector3(inward_x * 0.074, 0.0, 0.0)
	diff.rotation = Vector3(PI * 0.5, 0.0, 0.0)
	parent.add_child(diff)
	# Brushed-steel cylindrical end-caps sealing both ends of the frosted tube
	for ez: float in [-len_z * 0.5 - 0.008, len_z * 0.5 + 0.008]:
		var cap := _prop_cyl(0.0245, 0.0245, 0.020, steel_m, wall_pos + Vector3(inward_x * 0.074, 0.0, ez), parent, Vector3(PI * 0.5, 0.0, 0.0), false, 16)
		cap.gi_mode = GeometryInstance3D.GI_MODE_DISABLED

	var l := _omni_fixture_light(parent, wall_pos + Vector3(inward_x * 0.24, -0.02, 0.0), range_m, energy, col)
	l.shadow_blur = 2.0
	l.light_specular = 0.25
	l.distance_fade_begin = 14.0
	l.distance_fade_length = 3.0
	l.distance_fade_shadow = 19.0 # strictly >= begin+length+2 so shadows never drop before light fades out
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _wall_sconce_fixture(parent: Node3D, wall_pos: Vector3, inward_dir: Vector3, tube_len: float, energy: float, range_m: float, col: Color) -> Dictionary:
	## Wet-rated cylindrical LED wall sconce matching the vanity bar (works on N/S or E/W walls)
	var steel_m := _pbr_mat("brushed_steel", Color(0.68, 0.71, 0.74))
	var dark_m := _pbr_mat("powdercoat", Color(0.24, 0.26, 0.29))
	var n := inward_dir.normalized()
	var along_x := absf(n.z) >= absf(n.x)
	var bar_axis := Vector3(1.0, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, 1.0)
	var tube_rot := Vector3(0.0, 0.0, PI * 0.5) if along_x else Vector3(PI * 0.5, 0.0, 0.0)
	var arm_rot := Vector3(PI * 0.5, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, PI * 0.5)
	var plate_size := Vector3(tube_len + 0.04, 0.056, 0.020) if along_x else Vector3(0.020, 0.056, tube_len + 0.04)

	var plate := _prop_pbr_box(plate_size, dark_m, wall_pos + n * 0.010, parent, false, false)
	plate.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	for s: float in [-tube_len * 0.36, tube_len * 0.36]:
		var arm := _prop_cyl(0.009, 0.011, 0.068, steel_m, wall_pos + n * 0.040 + bar_axis * s, parent, arm_rot, false, 10)
		arm.gi_mode = GeometryInstance3D.GI_MODE_DISABLED

	var diff := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.021
	cm.bottom_radius = 0.021
	cm.height = tube_len
	cm.radial_segments = 16
	diff.mesh = cm
	var m := StandardMaterial3D.new()
	m.albedo_color = col.lerp(Color.WHITE, 0.55)
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = 1.65
	m.roughness = 0.24
	diff.material_override = m
	diff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	diff.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	diff.position = wall_pos + n * 0.072
	diff.rotation = tube_rot
	parent.add_child(diff)
	for e: float in [-tube_len * 0.5 - 0.008, tube_len * 0.5 + 0.008]:
		var cap := _prop_cyl(0.0235, 0.0235, 0.020, steel_m, wall_pos + n * 0.072 + bar_axis * e, parent, tube_rot, false, 16)
		cap.gi_mode = GeometryInstance3D.GI_MODE_DISABLED

	var l := _omni_fixture_light(parent, wall_pos + n * 0.24 + Vector3(0.0, -0.02, 0.0), range_m, energy, col)
	l.shadow_blur = 2.0
	l.light_specular = 0.25
	l.distance_fade_begin = 12.0
	l.distance_fade_length = 3.0
	l.distance_fade_shadow = 17.0 # strictly >= begin+length+2 so shadows never drop before light fades out
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _ceiling_panel_fixture(parent: Node3D, pos: Vector3, size_xz: Vector2, energy: float, range_m: float, col: Color) -> Dictionary:
	## Flush-mounted rectangular LED ceiling panel for basement bays + 1:1 SHADOW_CUBE light
	var diff := _fixture_bar(parent, pos, Vector3(size_xz.x, 0.035, size_xz.y), col, 1.9)
	var l := _omni_fixture_light(parent, pos - Vector3(0.0, 0.14, 0.0), range_m, energy, col)
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _fixture_bar(parent: Node3D, pos: Vector3, size: Vector3, col: Color, emission_mult: float = 1.9) -> MeshInstance3D:
	## Anodized aluminum fixture housing + glowing frosted diffuser (shadow & static GI OFF so
	## toggling a switch off drops VoxelGI to pure 0 with zero baked-in glow!)
	var bezel := MeshInstance3D.new()
	var bbm := BoxMesh.new()
	bbm.size = Vector3(size.x + 0.05, size.y * 0.72, size.z + 0.05)
	bezel.mesh = bbm
	bezel.material_override = _mat(Color(0.24, 0.25, 0.28), 0.50)
	bezel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bezel.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	bezel.position = pos + Vector3(0.0, size.y * 0.18, 0.0)
	parent.add_child(bezel)

	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	var m := StandardMaterial3D.new()
	m.albedo_color = col.lerp(Color.WHITE, 0.55)
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = emission_mult
	m.roughness = 0.28
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mi.position = pos - Vector3(0.0, size.y * 0.12, 0.0)
	parent.add_child(mi)
	return mi

func _omni_fixture_light(parent: Node3D, pos: Vector3, range_m: float, energy: float, col: Color) -> OmniLight3D:
	## Exact linear SHADOW_CUBE + BAKE_DYNAMIC for real-time VoxelGI multi-bounce reflection!
	var l := OmniLight3D.new()
	l.position = pos
	l.omni_range = range_m
	l.omni_attenuation = 1.12
	l.light_energy = energy * 1.12
	l.light_color = col
	l.light_indirect_energy = 1.15
	l.light_bake_mode = Light3D.BAKE_DYNAMIC
	l.shadow_enabled = true
	l.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	l.shadow_bias = 0.03
	l.shadow_normal_bias = 0.14 # < half 30 cm printed wall thickness so shadows never skip thin seams/eaves
	l.shadow_blur = 1.0
	l.distance_fade_enabled = true
	l.distance_fade_begin = 24.0
	l.distance_fade_length = 4.0
	# Keep shadow fade strictly beyond light fade (24+4=28 m) while spanning full 24 m hab diagonal cleanly.
	l.distance_fade_shadow = 30.0
	parent.add_child(l)
	return l

func _add_switch_panel(parent: Node3D, pos: Vector3, facing_yaw: float, title: String, entries: Array, default_on: bool = true) -> Array[Node]:
	## Wall-mounted switch plate (local +Z faces into room) with individual clickable rockers
	var created_switches: Array[Node] = []
	var panel_root := Node3D.new()
	panel_root.name = "SwitchPanel_" + title.replace(" ", "_")
	panel_root.position = pos
	panel_root.rotation.y = facing_yaw
	parent.add_child(panel_root)

	var count := entries.size()
	var pitch_x := 0.074
	var plate_w := maxf(0.115, float(count) * pitch_x + 0.044)
	var plate_h := 0.175
	var plate_d := 0.016

	# Wall plate bezel
	var plate := MeshInstance3D.new()
	var pm := BoxMesh.new()
	pm.size = Vector3(plate_w, plate_h, plate_d)
	plate.mesh = pm
	plate.material_override = _mat(Color(0.22, 0.23, 0.25), 0.55)
	plate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plate.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	plate.position = Vector3(0.0, 0.0, plate_d * 0.5)
	panel_root.add_child(plate)

	# Crisp flush header label on plate top
	var hdr := Label3D.new()
	hdr.text = title
	hdr.font_size = 18
	hdr.pixel_size = 0.0009
	hdr.modulate = Color(0.88, 0.87, 0.84)
	hdr.outline_size = 4
	hdr.outline_modulate = Color(0.08, 0.08, 0.09)
	hdr.position = Vector3(0.0, plate_h * 0.5 - 0.022, plate_d + 0.002)
	panel_root.add_child(hdr)

	var rocker_mat := _mat(Color(0.82, 0.80, 0.76), 0.42)
	var recess_mat := _mat(Color(0.12, 0.13, 0.14), 0.75)

	for i in range(count):
		var entry: Dictionary = entries[i]
		var sw_label: String = entry["label"]
		var fx: Dictionary = entry["fx"]
		var sx := (float(i) - float(count - 1) * 0.5) * pitch_x

		# Individual interactive collider on collision layer 2
		var sw := StaticBody3D.new()
		sw.set_script(LightSwitchScript)
		sw.position = Vector3(sx, -0.006, plate_d)
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(0.064, 0.115, 0.045)
		cs.shape = box
		cs.position = Vector3(0.0, 0.0, 0.014)
		sw.add_child(cs)
		panel_root.add_child(sw)

		# Switch recess frame
		var rec := MeshInstance3D.new()
		var rm := BoxMesh.new()
		rm.size = Vector3(0.036, 0.064, 0.008)
		rec.mesh = rm
		rec.material_override = recess_mat
		rec.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		rec.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		rec.position = Vector3(0.0, 0.0, 0.003)
		sw.add_child(rec)

		# Physical tilting rocker paddle
		var pivot := Node3D.new()
		pivot.position = Vector3(0.0, 0.0, 0.007)
		sw.add_child(pivot)
		var paddle := MeshInstance3D.new()
		var pad_m := BoxMesh.new()
		pad_m.size = Vector3(0.028, 0.052, 0.012)
		paddle.mesh = pad_m
		paddle.material_override = rocker_mat
		paddle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		paddle.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		paddle.position = Vector3(0.0, 0.0, 0.004)
		pivot.add_child(paddle)

		# Tiny glowing status LED right above rocker (green=ON, dim red=OFF)
		var led := MeshInstance3D.new()
		var lm := BoxMesh.new()
		lm.size = Vector3(0.016, 0.006, 0.006)
		led.mesh = lm
		var lmat := StandardMaterial3D.new()
		lmat.emission_enabled = true
		lmat.roughness = 0.25
		led.material_override = lmat
		led.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		led.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		led.position = Vector3(0.0, 0.041, 0.004)
		sw.add_child(led)

		# Mini tag beneath each rocker on multi-switch panels
		if count > 1:
			var tag := Label3D.new()
			tag.text = sw_label
			tag.font_size = 13
			tag.pixel_size = 0.00072
			tag.modulate = Color(0.82, 0.81, 0.78)
			tag.outline_size = 3
			tag.outline_modulate = Color(0.05, 0.05, 0.06)
			tag.position = Vector3(0.0, -0.054, 0.003)
			sw.add_child(tag)

		var diffs: Array[MeshInstance3D] = []
		var diff_dim_entries: Array[Dictionary] = []
		for d in fx["diffusers"]:
			diffs.append(d)
			if d is MeshInstance3D:
				(d as MeshInstance3D).set_meta("no_batch", true)
				if (d as MeshInstance3D).material_override is StandardMaterial3D:
					var dm := (d as MeshInstance3D).material_override as StandardMaterial3D
					diff_dim_entries.append({"mat": dm, "base_emission": dm.emission_energy_multiplier})
		var sw_light: Light3D = fx["light"] as Light3D
		var base_e: float = sw_light.light_energy if sw_light != null else 0.0
		var start_on: bool = bool(entry.get("start_on", default_on))
		sw.setup(sw_label, sw_light, diffs, pivot, lmat, start_on)
		_dimmable_fixtures.append({
			"light": sw_light,
			"base_energy": base_e,
			"diffusers": diff_dim_entries,
			"switch": sw,
			"hab": _cur_hab_tag,
		})
		sw.toggled.connect(func(_on: bool) -> void:
			_apply_night_dimming()
		)
		created_switches.append(sw)
	return created_switches


func _build_switch_key(sw: Node) -> String:
	## Stable deterministic key for any wall switch across H1/H2/H3: "<hab>:<panel>:<label>".
	var parts: Array[String] = []
	var cur := sw.get_parent()
	while cur != null and cur != self:
		var nm := String(cur.name)
		if not nm.begins_with("@"):
			parts.insert(0, nm)
		cur = cur.get_parent()
	var hab_part := parts[0] if parts.size() >= 1 else "Site"
	var panel_part := parts[parts.size() - 1] if parts.size() >= 2 else (parts[0] if parts.size() == 1 else "Panel")
	var sw_lbl := String(sw.get("switch_name")) if "switch_name" in sw else String(sw.name)
	return "%s:%s:%s" % [hab_part, panel_part, sw_lbl]


func serialize_site_state() -> Dictionary:
	## Save ON/OFF state of every H1/H2/H3 wall light switch + airlock pressure & hatch states.
	var switches_out: Dictionary = {}
	var seen_counts: Dictionary = {}
	for entry: Dictionary in _dimmable_fixtures:
		var sw_v: Variant = entry.get("switch", null)
		if sw_v is Node and is_instance_valid(sw_v):
			var sw := sw_v as Node
			var base_k := _build_switch_key(sw)
			var idx := int(seen_counts.get(base_k, 0))
			seen_counts[base_k] = idx + 1
			var final_k := base_k if idx == 0 else ("%s#%d" % [base_k, idx])
			switches_out[final_k] = bool(sw.call("get_manual_on")) if sw.has_method("get_manual_on") else (bool(sw.get("_is_on")) if "_is_on" in sw else true)

	var airlocks_out: Dictionary = {}
	for hab_key in _hab_doors.keys():
		var doors_v: Variant = _hab_doors[hab_key]
		if not (doors_v is Dictionary):
			continue
		var ctrl_v: Variant = (doors_v as Dictionary).get("airlock", null)
		if ctrl_v is Node and is_instance_valid(ctrl_v):
			var ctrl := ctrl_v as Node
			var st := int(ctrl.get("state")) if "state" in ctrl else 0
			var kpa := float(ctrl.get("pressure_kpa")) if "pressure_kpa" in ctrl else 101.3
			var inner_open := (float(ctrl.get("_inner_t")) > 0.5) if "_inner_t" in ctrl else false
			var outer_open := (float(ctrl.get("_outer_t")) > 0.5) if "_outer_t" in ctrl else false
			airlocks_out[String(hab_key)] = {
				"state": st,
				"pressure_kpa": kpa,
				"is_pressurized": (st == 0 or kpa > 50.0),
				"inner_open": inner_open,
				"outer_open": outer_open,
			}

	return {
		"switches": switches_out,
		"airlocks": airlocks_out,
	}


func deserialize_site_state(state: Dictionary) -> void:
	## Restore every H1/H2/H3 wall light switch (rockers, LEDs, night-dimmed light energies & probes)
	## and airlock pressure/hatch states safely with strict interlock enforcement.
	if state.is_empty():
		return

	var switches_v: Variant = state.get("switches", {})
	if switches_v is Dictionary and not (switches_v as Dictionary).is_empty():
		var switches_map := switches_v as Dictionary
		var seen_counts: Dictionary = {}
		for entry: Dictionary in _dimmable_fixtures:
			var sw_v: Variant = entry.get("switch", null)
			if sw_v is Node and is_instance_valid(sw_v):
				var sw := sw_v as Node
				var base_k := _build_switch_key(sw)
				var idx := int(seen_counts.get(base_k, 0))
				seen_counts[base_k] = idx + 1
				var final_k := base_k if idx == 0 else ("%s#%d" % [base_k, idx])
				if switches_map.has(final_k):
					var want_on := bool(switches_map[final_k])
					if sw.has_method("set_manual_on"):
						sw.call("set_manual_on", want_on)
					else:
						if "_is_on" in sw:
							sw.set("_is_on", want_on)
						if sw.has_method("_apply_state"):
							sw.call("_apply_state")
		_occ_dirty = true
		update_room_occupancy_lighting(true)
		_apply_night_dimming()

	var airlocks_v: Variant = state.get("airlocks", {})
	if airlocks_v is Dictionary and not (airlocks_v as Dictionary).is_empty():
		var airlocks_map := airlocks_v as Dictionary
		for hab_key in _hab_doors.keys():
			var hk := String(hab_key)
			if not airlocks_map.has(hk):
				continue
			var doors_v: Variant = _hab_doors[hab_key]
			if not (doors_v is Dictionary):
				continue
			var ctrl_v: Variant = (doors_v as Dictionary).get("airlock", null)
			if not (ctrl_v is Node and is_instance_valid(ctrl_v)):
				continue
			var ctrl := ctrl_v as Node
			var adata_v: Variant = airlocks_map[hk]
			if not (adata_v is Dictionary):
				continue
			var adata := adata_v as Dictionary
			var is_press := bool(adata.get("is_pressurized", int(adata.get("state", 0)) == 0))
			var settled_state := 0 if is_press else 2 # HAB_PRESSURE or MARS_AMBIENT
			var settled_kpa := 101.3 if is_press else 0.6
			var inner_open := bool(adata.get("inner_open", false)) if is_press else false
			var outer_open := bool(adata.get("outer_open", false)) if (not is_press) else false
			if "state" in ctrl:
				ctrl.set("state", settled_state)
			if "pressure_kpa" in ctrl:
				ctrl.set("pressure_kpa", settled_kpa)
			if "_inner_t" in ctrl:
				ctrl.set("_inner_t", 1.0 if inner_open else 0.0)
				ctrl.set("_inner_target", 1.0 if inner_open else 0.0)
			if "_outer_t" in ctrl:
				ctrl.set("_outer_t", 1.0 if outer_open else 0.0)
				ctrl.set("_outer_target", 1.0 if outer_open else 0.0)
			if "_auto_close_timer" in ctrl:
				ctrl.set("_auto_close_timer", 6.0 if (inner_open or outer_open) else 0.0)
			if "_inner_door" in ctrl and ctrl.get("_inner_door") is Node3D:
				var idoor := ctrl.get("_inner_door") as Node3D
				idoor.position = ctrl.get("_inner_open_pos") if inner_open else ctrl.get("_inner_closed_pos")
			if "_outer_door" in ctrl and ctrl.get("_outer_door") is Node3D:
				var odoor := ctrl.get("_outer_door") as Node3D
				odoor.position = ctrl.get("_outer_open_pos") if outer_open else ctrl.get("_outer_closed_pos")
			if ctrl.has_method("_refresh_visuals"):
				ctrl.call("_refresh_visuals")
			ctrl.set_physics_process(inner_open or outer_open)

func _bake_static_shell() -> void:
	## Convert each hab's PrintShellCSG into a pure static MeshInstance3D for fast rendering and crisp occlusion
	await get_tree().process_frame
	var to_bake := _print_csgs.duplicate()
	_print_csgs.clear()
	_print_csg = null
	for csg: CSGCombiner3D in to_bake:
		if csg != null and is_instance_valid(csg):
			var csg_parent := csg.get_parent()
			var baked_mesh: Mesh = csg.bake_static_mesh()
			var baked_shape: Shape3D = csg.bake_collision_shape()
			if baked_mesh != null and csg_parent != null:
				var mi := MeshInstance3D.new()
				mi.name = "PrintShellBaked"
				mi.mesh = baked_mesh
				mi.material_override = _ensure_print_mat()
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
				mi.extra_cull_margin = 6.0
				mi.transform = csg.transform
				if baked_shape != null:
					var body := StaticBody3D.new()
					body.collision_layer = 1
					body.collision_mask = 0
					var cs := CollisionShape3D.new()
					cs.shape = baked_shape
					body.add_child(cs)
					mi.add_child(body)
				csg_parent.add_child(mi)
				# Preserve hidden stage collision state ONLY if parent Block 2 stage is currently hidden!
				var is_b2_csg := String(csg_parent.get_path()).contains("Block2_") or String(csg_parent.get_path()).contains("/H4/") or String(csg_parent.get_path()).contains("/H5/") or String(csg_parent.get_path()).contains("/H6/")
				if is_b2_csg and csg_parent is Node3D and not (csg_parent as Node3D).is_visible_in_tree():
					_set_subtree_collision_enabled(mi, false)
				csg.visible = false
				csg.use_collision = false
				csg.queue_free()
	_static_shell_baked = true
	_cull_dirty = true
	_update_hab_light_culling(true)

func _sanity_log() -> void:
	print("Sanity: 3 aligned H2-class habs (H1=-30, H2=0, H3=+30) + 2 circular brick basement tunnels")
	print("Sanity: ISRU precast basalt-concrete floor planks + lavacrete walls & 24-span CHAPEA vaulted roofs")
	print("Sanity: Static box batching + distance-faded SHADOW_CUBE lights + 1440p fullscreen adaptive VSync")
	print("Sanity: F1 living · F2 basement cutaway · F3 stair top · F4 roof toggle · F11 fullscreen")

func _build_hud_hint() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.anchor_left = 0.0
	panel.anchor_top = 1.0
	panel.anchor_right = 0.0
	panel.anchor_bottom = 1.0
	panel.offset_left = 16
	panel.offset_top = -86
	panel.offset_right = 420
	panel.offset_bottom = -16
	layer.add_child(panel)
	var label := Label.new()
	label.text = "WASD · Click/F Interact · [ / ] Sens · O Settings · Tab Lab · B Build · T +24h\nF1 Living · F2 Basement · F3 Stair · F6 Player Lab · F11 Fullscreen"
	label.add_theme_font_size_override("font_size", 12)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(label)
